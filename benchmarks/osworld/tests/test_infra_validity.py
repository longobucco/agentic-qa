"""P2 end to end: the official score and infrastructural validity stay separate (INC-2026-11-15-01).

The rule is data/inconclusive_rule.py, frozen in its own commit before anything applied it. These
tests check the three things that make the separation real rather than nominal:

1. the probe is decisive and fails closed;
2. the verdict the official checker produced is left byte for byte, whatever the probe says;
3. the class is derived from the probe ALONE, so it cannot depend on the outcome -- the same
   verdict gets a different class when the environment was gone, and the same environment gets
   the same class whatever the verdict.

Plus the repetition rule, which decides whether an inconclusive attempt may be run again.
"""
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from benchmarks.osworld.data import inconclusive_rule as rule
from benchmarks.osworld.runners import gpt_astra

DAYTONA_400 = ('{"statusCode":400,"message":"bad request: failed to resolve container IP after 3 '
               'attempts: no IP address found. Is the Sandbox started?","code":'
               '"SANDBOX_NOT_RUNNING"}')


class _Ctrl:
    def __init__(self, out):
        self._out = out

    def execute(self, command, *, shell=False, timeout=120, **_):
        if isinstance(self._out, Exception):
            raise self._out
        return self._out


# --- the probe --------------------------------------------------------------------------------

def test_a_live_guest_is_reachable():
    assert gpt_astra._guest_reachable_after_agent(_Ctrl("")) is True


def test_a_dead_guest_is_not_reachable_even_though_it_answered():
    """The proxy answers with a 400 body that Controller.execute returns as if it were output."""
    assert gpt_astra._guest_reachable_after_agent(_Ctrl(DAYTONA_400)) is False


def test_an_exception_is_not_reachable():
    assert gpt_astra._guest_reachable_after_agent(_Ctrl(RuntimeError("reset"))) is False


def test_no_controller_is_not_a_probe_result():
    """Nothing was provisioned: None, so the rule says UNKNOWN rather than inventing a failure."""
    assert gpt_astra._guest_reachable_after_agent(None) is None


# --- the rule ---------------------------------------------------------------------------------

def test_the_class_comes_from_the_probe_alone():
    assert rule.classify({"guest_reachable_after_agent": True}) == rule.AGENT_EVIDENCE
    assert rule.classify({"guest_reachable_after_agent": False}) == rule.INCONCLUSIVE_ENVIRONMENT
    assert rule.classify({"guest_reachable_after_agent": None}) == rule.UNKNOWN
    assert rule.classify(None) == rule.UNKNOWN


def test_an_empty_artefact_capture_alone_never_makes_a_run_inconclusive():
    """Declared limitation: an agent that never created the file also leaves files_captured 0."""
    assert rule.classify({"guest_reachable_after_agent": True,
                          "artefact_capture_files": 0}) == rule.AGENT_EVIDENCE


def test_inconclusive_classes_are_excluded_from_pass_rates():
    assert rule.INCONCLUSIVE_ENVIRONMENT in rule.EXCLUDED_FROM_PASS_RATE
    assert rule.UNKNOWN in rule.EXCLUDED_FROM_PASS_RATE
    assert rule.AGENT_EVIDENCE not in rule.EXCLUDED_FROM_PASS_RATE


def test_the_repetition_rule_allows_one_retry_and_no_more():
    E, A = rule.INCONCLUSIVE_ENVIRONMENT, rule.AGENT_EVIDENCE
    assert rule.may_repeat(1, [E]) is True                      # first attempt inconclusive
    assert rule.may_repeat(2, [E, E]) is False                  # cap reached
    assert rule.may_repeat(1, [A]) is False                     # it has a verdict: never repeat
    assert rule.may_repeat(2, [E, A]) is False
    assert rule.may_repeat(0, []) is False
    assert rule.MAX_REPEATS == 1


# --- the record, end to end -------------------------------------------------------------------

def _validity(probe, eval_rec=None, final_png=False):
    out = Path(tempfile.mkdtemp())
    if final_png:
        (out / "final.png").write_bytes(b"\x89PNG")
    return gpt_astra._infra_validity(probe, out, eval_rec or {})


def test_the_record_names_the_rule_in_force():
    rec = _validity(True)
    assert rec["rule_sha256"] == rule.rule_hash()
    assert rec["evidence_class"] == rule.AGENT_EVIDENCE


def test_a_dead_guest_is_recorded_as_inconclusive_with_its_audit_fields():
    rec = _validity(False, {"artefact_capture": {"files_captured": 0,
                                                 "expected_getters": [{"type": "vm_file"}]}})
    assert rec["guest_reachable_after_agent"] is False
    assert rec["evidence_class"] == rule.INCONCLUSIVE_ENVIRONMENT
    assert rec["artefact_capture_files"] == 0            # recorded
    assert rec["expected_getters"] == [{"type": "vm_file"}]
    assert rec["final_screenshot_present"] is False


def test_the_same_verdict_gets_different_classes_and_the_verdict_is_untouched():
    """The separation, stated as a test: FAILURE is still FAILURE either way."""
    dead = _validity(False)
    live = _validity(True)
    assert dead["evidence_class"] != live["evidence_class"]
    # neither record carries, mentions or alters a verdict
    for rec in (dead, live):
        assert "verdict" not in rec and "reward" not in rec


def test_the_official_verdict_survives_an_unreachable_guest_in_a_real_run(monkeypatch, tmp_path):
    """A run whose guest is gone keeps the checker's verdict on disk and gains the second axis."""
    task = {"id": "t", "instruction": "do it", "related_apps": ["libreoffice_calc"],
            "evaluator": {"func": "exact_match", "result": {"type": "vm_file"}}}
    with patch.object(gpt_astra, "run_codex_meta", return_value=_meta()), \
         patch.object(gpt_astra, "_codex_version", return_value="codex-cli 0.153.4"), \
         patch.object(gpt_astra, "_score", return_value={"verdict": "FAILURE", "reward": 0.0}), \
         patch.object(gpt_astra, "_capture_eval_state", return_value=None), \
         patch.object(gpt_astra, "protocol_wait", lambda s: None), \
         patch.object(gpt_astra, "_guest_reachable_after_agent", return_value=False), \
         patch.object(gpt_astra, "_official_audit", return_value={
             "agent_non_computer_tool_calls": [], "agent_context_leaks": [],
             "agent_offered_tools": None}), \
         patch.object(gpt_astra, "read_mcp_state",
                      return_value={"started": True, "steps_used": 3, "max_steps": 100}):
        gpt_astra.run(task, env=_Env(), out=tmp_path)
    res = json.loads((tmp_path / "result.json").read_text())
    ev = json.loads((tmp_path / "eval.json").read_text())
    assert ev["verdict"] == "FAILURE" and ev["reward"] == 0.0      # untouched
    iv = res["infra_validity"]
    assert iv["guest_reachable_after_agent"] is False
    assert iv["evidence_class"] == rule.INCONCLUSIVE_ENVIRONMENT
    assert iv["rule_sha256"] == rule.rule_hash()


def _meta(result="DONE", raw=None):
    raw = raw if raw is not None else json.dumps(
        {"type": "item.completed",
         "item": {"id": "i0", "type": "agent_message", "text": result}}) + "\n"
    return {"result": result, "session_id": "s1", "usage": {}, "errors": None, "is_error": False,
            "timed_out": False, "returncode": 0, "num_turns": 1, "tool_calls": 1,
            "mcp_tool_calls": 1, "non_mcp_tool_calls": 0, "tool_names": [], "events": [],
            "raw": raw, "stderr": ""}


class _Env:
    browser = type("C", (), {"base_url": "http://controller"})()
    setup_error = None
