"""Validity classifier for focused screening (handles tool surface violation with evidence_class=None)."""

from __future__ import annotations


def classify_episode_validity(
    evidence_class: str | None,
    verdict: str | None,
    eval_reason: str | None,
    agent_returncode: int | None,
) -> tuple[bool, str]:
    """Return (is_valid, reason).

    - AGENT_EVIDENCE + SUCCESS/FAILURE -> valid
    - evidence_class is None + FAILURE + 'tool surface violation' + rc == 0 -> valid (official evaluator rule)
    - anything else -> invalid (infra/ambiguous)
    """
    if evidence_class == "AGENT_EVIDENCE" and verdict in ("SUCCESS", "FAILURE"):
        return True, "agent_evidence"
    if (
        evidence_class is None
        and verdict == "FAILURE"
        and eval_reason
        and "tool surface violation" in eval_reason.lower()
        and agent_returncode == 0
    ):
        return True, "tool_surface_violation_official_failure"
    return False, f"invalid_or_ambiguous(ev={evidence_class}, verdict={verdict}, rc={agent_returncode})"
