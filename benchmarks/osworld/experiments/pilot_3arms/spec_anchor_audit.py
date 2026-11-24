"""Observable log parser for the Spec-Anchor arm.

Reads ONLY explicitly emitted artifacts (`agent_output.txt`, `conversation.jsonl`, `tool_audit.json`,
and explicit `text(...)` outputs in `rollout/`). Never reads or assumes access to internal model
reasoning items.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_CONTRACT_RE = re.compile(r"\[TASK_CONTRACT\](.*?)\[/TASK_CONTRACT\]", re.DOTALL | re.IGNORECASE)
_CHECK_RE = re.compile(r"\[SPEC_CHECK\](.*?)\[/SPEC_CHECK\]", re.DOTALL | re.IGNORECASE)
_MUTATING_ACTIONS = frozenset({
    "left_click", "right_click", "double_click", "triple_click", "middle_click",
    "left_click_drag", "left_mouse_down", "left_mouse_up", "type", "key", "hold_key",
})
_READONLY_ACTIONS = frozenset({"screenshot", "zoom", "scroll", "mouse_move", "wait"})


def _extract_blocks(text: str) -> tuple[list[str], list[str]]:
    contracts = [m.group(1).strip() for m in _CONTRACT_RE.finditer(text or "")]
    checks = [m.group(1).strip() for m in _CHECK_RE.finditer(text or "")]
    return contracts, checks


def parse_spec_anchor_run(run_dir: Path) -> dict[str, Any]:
    """Extract strictly observable Spec-Anchor telemetry from a completed run directory."""
    run_dir = Path(run_dir)
    contracts: list[str] = []
    checks: list[str] = []

    out_txt = (run_dir / "agent_output.txt").read_text(errors="replace") if (run_dir / "agent_output.txt").exists() else ""
    c1, k1 = _extract_blocks(out_txt)
    contracts.extend(c1)
    checks.extend(k1)

    # Check explicit Code Mode text(...) outputs in rollout (NOT reasoning items!)
    roll_dir = run_dir / "rollout"
    if roll_dir.is_dir():
        for rf in sorted(roll_dir.glob("rollout-*.jsonl")):
            for line in rf.read_text(errors="replace").splitlines():
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                if rec.get("type") != "response_item":
                    continue
                payload = rec.get("payload") or {}
                if payload.get("type") == "custom_tool_call_output":
                    out_str = str(payload.get("output") or "")
                    rc, rk = _extract_blocks(out_str)
                    contracts.extend(rc)
                    checks.extend(rk)

    # Measure observable post-mutation verification actions from tool_audit.json
    total_computer_calls = 0
    last_mutating_idx = -1
    readonly_after_last_mutation = 0
    ta_path = run_dir / "tool_audit.json"
    if ta_path.exists():
        try:
            ta = json.loads(ta_path.read_text())
        except ValueError:
            ta = {}
        completed = [c for c in ta.get("tool_calls", []) if c.get("event") == "item.completed"]
        total_computer_calls = len(completed)
        for idx, call in enumerate(completed):
            args = call.get("arguments")
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except ValueError:
                    args = {}
            if not isinstance(args, dict):
                continue
            acts = args.get("actions") if isinstance(args.get("actions"), list) else [args]
            names = [a.get("action") for a in acts if isinstance(a, dict)]
            if any(n in _MUTATING_ACTIONS for n in names):
                last_mutating_idx = idx
        if last_mutating_idx >= 0:
            for call in completed[last_mutating_idx + 1:]:
                args = call.get("arguments")
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except ValueError:
                        args = {}
                acts = args.get("actions") if isinstance(args, dict) and isinstance(args.get("actions"), list) else ([args] if isinstance(args, dict) else [])
                names = [a.get("action") for a in acts if isinstance(a, dict)]
                if names and all(n in _READONLY_ACTIONS for n in names):
                    readonly_after_last_mutation += 1

    return {
        "has_explicit_task_contract": bool(contracts),
        "has_explicit_spec_check": bool(checks),
        "contract_blocks": contracts,
        "spec_check_blocks": checks,
        "total_computer_calls": total_computer_calls,
        "readonly_checks_after_last_mutation": readonly_after_last_mutation,
        "uses_internal_reasoning": False,
    }
