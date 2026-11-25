"""Unit tests for focused_validity.py."""

from benchmarks.osworld.experiments.pilot_3arms.focused_validity import classify_episode_validity


def test_agent_evidence_valid():
    ok, _ = classify_episode_validity("AGENT_EVIDENCE", "SUCCESS", "official", 0)
    assert ok is True


def test_tool_surface_violation_none_valid():
    ok, reason = classify_episode_validity(None, "FAILURE", "tool surface violation: exec.clock__curr_time", 0)
    assert ok is True
    assert "tool_surface_violation" in reason


def test_ambiguous_none_invalid():
    ok, _ = classify_episode_validity(None, "FAILURE", "timeout", 1)
    assert ok is False
