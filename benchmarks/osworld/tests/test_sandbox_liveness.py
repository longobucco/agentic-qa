"""A liveness probe must fail CLOSED (INC-2026-11-15-01), and the failure must reach the verdict.

An unreachable guest means "not running", never "running". The defect was the opposite:
`Controller.execute` returns the proxy's own error body as if it were the command's output
(`json.loads(out).get("output", out)` -- a Daytona 400 {"code":"SANDBOX_NOT_RUNNING"} has no
"output" key), and a non-empty error body read as `pgrep` output made _process_running report a
running process on a dead sandbox. Both guards of _verify_launches then passed (_window_mapped
deliberately falls back to True when wmctrl errors), so setup_error stayed None and the run was
scored as an agent FAILURE at 2-3 steps. 3 of 69 runs of the first stage-3 attempt.

The second half of the file is the propagation: a non-None setup_error must become
ENVIRONMENT_ERROR with the agent never driven, so a broken environment can never be charged to
the agent.
"""
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from benchmarks.osworld.env import sandbox
from benchmarks.osworld.runners import gpt_astra

# The exact body observed on 14-15/11, not a facsimile.
DAYTONA_400 = ('{"statusCode":400,"message":"bad request: failed to resolve container IP after 3 '
               'attempts: no IP address found. Is the Sandbox started?","code":'
               '"SANDBOX_NOT_RUNNING","timestamp":"2026-11-14T21:36:26.516374029Z","path":'
               '"/sandboxes/e39bf7c0/toolbox/proxy/5000/setup/execute","method":"POST"}')


class _Ctrl:
    """Answers every execute() the same way, which is what a dead sandbox does."""

    def __init__(self, out):
        self._out = out
        self.calls = []

    def execute(self, command, *, shell=False, timeout=120, **_):
        self.calls.append(command)
        if isinstance(self._out, Exception):
            raise self._out
        return self._out


# --- the probe itself -------------------------------------------------------------------------

def test_a_dead_sandbox_is_not_a_running_process():
    assert sandbox._process_running(_Ctrl(DAYTONA_400), "gimp") is False


def test_an_unreachable_guest_is_not_a_running_process():
    assert sandbox._process_running(_Ctrl(RuntimeError("connection reset")), "gimp") is False


def test_real_pgrep_output_still_counts_as_running():
    assert sandbox._process_running(_Ctrl("1234\n"), "gimp") is True


def test_empty_pgrep_output_is_not_running():
    assert sandbox._process_running(_Ctrl(""), "gimp") is False


def test_a_guest_record_carrying_output_is_read_as_output():
    assert sandbox._process_running(
        _Ctrl('{"status":"success","output":"4321\\n","returncode":0}'), "gimp") is True


def test_json_looking_output_is_not_mistaken_for_an_error_record():
    assert sandbox._process_running(_Ctrl('{"pid": 99}'), "gimp") is True


# --- the probe reaching _verify_launches ------------------------------------------------------

def test_verify_launches_reports_a_dead_guest_instead_of_passing_it():
    """The link the incident turned on: with the probe failing closed, a launch step against a
    dead guest yields an error string rather than None."""
    steps = [{"type": "launch", "parameters": {"command": ["gimp"]}}]
    err = sandbox._verify_launches(_Ctrl(DAYTONA_400), steps, wait=0, retries=1)
    assert err is not None and "gimp" in err


def test_verify_launches_still_returns_none_when_the_app_is_really_up():
    steps = [{"type": "launch", "parameters": {"command": ["gimp"]}}]
    with patch.object(sandbox, "_window_mapped", return_value=True):
        assert sandbox._verify_launches(_Ctrl("4321\n"), steps, wait=0, retries=1) is None


# --- propagation to the verdict ---------------------------------------------------------------

class _EnvWithSetupError:
    browser = None
    setup_error = "launched app(s) never started/rendered: gimp"


def test_a_setup_error_becomes_environment_error_and_never_drives_the_agent():
    """End to end: a broken environment is a third outcome, not an agent failure.

    `ENVIRONMENT_ERROR` is excluded from pass rates (core.reporting), so this is the difference
    between a run that says nothing about the agent and a run charged against it.
    """
    out = Path(tempfile.mkdtemp())
    with patch.object(gpt_astra, "run_codex_meta") as meta:
        gpt_astra.run({"id": "t", "instruction": "do it", "evaluator": {}},
                      env=_EnvWithSetupError(), out=out)
    assert not meta.called, "the agent must not be driven against an unprepared environment"
    ev = json.loads((out / "eval.json").read_text())
    assert ev["verdict"] == "ENVIRONMENT_ERROR"
    assert ev["source"] == "environment"
    assert "gimp" in ev["reason"]
    res = json.loads((out / "result.json").read_text())
    assert res["setup_error"] == _EnvWithSetupError.setup_error
    assert res["answer"] == ""
