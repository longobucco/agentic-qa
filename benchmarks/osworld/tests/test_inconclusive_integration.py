"""The inconclusive rule, integrated: reporting, Gate C, and the pairs it leaves incomplete.

The rule (data/inconclusive_rule.py, frozen in its own commit) says a run whose guest was gone
when the agent stopped is not evidence about the agent. These tests check that every consumer of
a verdict honours that WITHOUT touching the verdict, and that the exclusions it causes are visible
rather than silent -- a task held out of a look sample because its environment broke is a
selection, and a silent selection is the thing the campaign's gates exist to prevent.

Covered here and nowhere else:
  * reporting excludes the class but keeps the verdict, and counts pre-rule runs separately;
  * Gate C does not let an inconclusive run complete a task, so no look is taken on it;
  * an incomplete pair is reported, with "still running" separated from "environment broke";
  * errors DURING scoring: an EVAL_ERROR run still carries the validity axis, so the two causes
    can be told apart.
"""
import json
from pathlib import Path

from benchmarks.osworld.data import inconclusive_rule as rule
from benchmarks.osworld.gates import sequential
from core import reporting

LOCK = json.loads((Path(__file__).resolve().parents[1] / "x22_campaign_lock.json").read_text())


def _run(tree_root, task, k, *, verdict="SUCCESS", evidence_class="AGENT_EVIDENCE",
         reachable=True, with_validity=True):
    d = tree_root / task / f"run_{k}"
    d.mkdir(parents=True)
    (d / "eval.json").write_text(json.dumps(
        {"id": task, "verdict": verdict, "reward": 1.0 if verdict == "SUCCESS" else 0.0,
         "source": "official"}))
    result = {"id": task, "bucket": "os", "answer": "DONE"}
    if with_validity:
        result["infra_validity"] = {"guest_reachable_after_agent": reachable,
                                    "evidence_class": evidence_class,
                                    "rule_sha256": rule.rule_hash()}
    (d / "result.json").write_text(json.dumps(result))
    return d


# --- the two lists must agree ------------------------------------------------------------------

def test_reporting_excluded_classes_match_the_frozen_rule():
    """core/ holds the list by value to stay independent of benchmarks/; it must not drift."""
    assert reporting._EXCLUDED_EVIDENCE_CLASSES == set(rule.EXCLUDED_FROM_PASS_RATE)


# --- reporting ---------------------------------------------------------------------------------

def test_reporting_excludes_an_inconclusive_run_without_touching_its_verdict(tmp_path):
    tree = tmp_path / "sys"
    _run(tree, "t1", 1, verdict="SUCCESS")
    d = _run(tree, "t2", 1, verdict="FAILURE",
             evidence_class=rule.INCONCLUSIVE_ENVIRONMENT, reachable=False)
    tasks = reporting.collect(tmp_path, "sys")
    runs = [r for v in tasks.values() for r in v["runs"]]
    assert {r["evidence_class"] for r in runs} == {"AGENT_EVIDENCE",
                                                   rule.INCONCLUSIVE_ENVIRONMENT}
    excluded = [r for r in runs if reporting._env_error(r)]
    assert len(excluded) == 1
    assert excluded[0]["verdict"] == "FAILURE"          # the verdict is reported as it stands
    # and on disk it is untouched
    assert json.loads((d / "eval.json").read_text())["verdict"] == "FAILURE"


def test_a_pre_rule_run_is_counted_but_flagged_as_unclassified(tmp_path):
    """Historical trees must keep the pass rates they always had, and say so."""
    tree = tmp_path / "sys"
    _run(tree, "t1", 1, verdict="FAILURE", with_validity=False)
    run = reporting.collect(tmp_path, "sys")["t1"]["runs"][0]
    assert run["evidence_class"] is None
    assert reporting._env_error(run) is False           # still in the denominator
    assert reporting._unclassified(run) is True         # but counted and printed


def test_an_inconclusive_verdict_stays_excluded_on_its_own_ground(tmp_path):
    """The two grounds are independent: EVAL_ERROR is excluded even when the guest was fine."""
    tree = tmp_path / "sys"
    _run(tree, "t1", 1, verdict="EVAL_ERROR")
    run = reporting.collect(tmp_path, "sys")["t1"]["runs"][0]
    assert run["evidence_class"] == "AGENT_EVIDENCE"
    assert reporting._env_error(run) is True


def test_an_error_during_scoring_still_carries_the_validity_axis(tmp_path):
    """Coverage of errors DURING scoring: the probe is taken before the checker runs, so an
    EVAL_ERROR says whether the guest was there -- which separates "the evaluator broke" from
    "there was nothing left to evaluate"."""
    tree = tmp_path / "sys"
    _run(tree, "t1", 1, verdict="EVAL_ERROR", evidence_class=rule.INCONCLUSIVE_ENVIRONMENT,
         reachable=False)
    _run(tree, "t2", 1, verdict="EVAL_ERROR")
    runs = {t: v["runs"][0] for t, v in reporting.collect(tmp_path, "sys").items()}
    assert runs["t1"]["guest_reachable_after_agent"] is False
    assert runs["t2"]["guest_reachable_after_agent"] is True
    assert all(reporting._env_error(r) for r in runs.values())


# --- Gate C ------------------------------------------------------------------------------------

def _stage3(tmp_path):
    g = {x["arm"]: x for x in LOCK["groups"] if x["stage"] == 3}
    return ((tmp_path / g["a0"]["tree"]), (tmp_path / g["e1card2"]["tree"]),
            LOCK["stage3"]["strata"][LOCK["stage3"]["primary_stratum"]],
            LOCK["stage3"]["runs_per_task"])


def test_gate_c_does_not_let_an_inconclusive_run_complete_a_task(tmp_path, capsys):
    base, arm, tasks, runs = _stage3(tmp_path)
    task = tasks[0]
    for k in range(1, runs + 1):
        _run(base, task, k, verdict="SUCCESS")
    _run(arm, task, 1, verdict="SUCCESS")
    _run(arm, task, 2, verdict="FAILURE",
         evidence_class=rule.INCONCLUSIVE_ENVIRONMENT, reachable=False)
    rows, _ = sequential.paired(LOCK, tmp_path)
    assert rows == [], "a task with an inconclusive run must not enter a look"
    out = capsys.readouterr().out
    assert "held out of the look sample by inconclusive runs" in out
    assert task[:8] in out


def test_gate_c_completes_a_task_whose_runs_are_all_conclusive(tmp_path):
    base, arm, tasks, runs = _stage3(tmp_path)
    task = tasks[0]
    for k in range(1, runs + 1):
        _run(base, task, k, verdict="SUCCESS")
        _run(arm, task, k, verdict="FAILURE")
    rows, _ = sequential.paired(LOCK, tmp_path)
    assert len(rows) == 1 and rows[0]["task"] == task
    assert rows[0]["base_pass"] == runs and rows[0]["arm_pass"] == 0


def test_a_task_still_running_is_not_reported_as_held_out(tmp_path, capsys):
    """The two reasons a pair is incomplete are not the same finding and must not be merged."""
    base, arm, tasks, runs = _stage3(tmp_path)
    task = tasks[0]
    _run(base, task, 1, verdict="SUCCESS")          # only one of the declared runs so far
    _run(arm, task, 1, verdict="SUCCESS")
    rows, _ = sequential.paired(LOCK, tmp_path)
    assert rows == []
    assert "held out of the look sample" not in capsys.readouterr().out


def test_a_pre_rule_run_still_completes_a_task_for_gate_c(tmp_path):
    """Gate C must not retro-exclude the runs of a tree produced before the rule."""
    base, arm, tasks, runs = _stage3(tmp_path)
    task = tasks[0]
    for k in range(1, runs + 1):
        _run(base, task, k, verdict="SUCCESS", with_validity=False)
        _run(arm, task, k, verdict="SUCCESS", with_validity=False)
    rows, _ = sequential.paired(LOCK, tmp_path)
    assert len(rows) == 1
