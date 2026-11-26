#!/usr/bin/env python3
"""Causal ARL detector prototype and calibration sweep ONLY on the Calibration Set.

Never touches the Verification Set during calibration.
Parses conversation.jsonl step-by-step (only mcp_tool_call tool='computer')
and evaluates pixel diffs causally using only observations up to step t.
"""

from __future__ import annotations

import base64
import io
import json
import math
import pathlib
from dataclasses import dataclass
from typing import Any

import numpy as np
from PIL import Image

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
AUDIT_DIR = REPO_ROOT / "benchmarks/osworld/experiments/arl_audit"
AUDIT_SET_PATH = AUDIT_DIR / "audit_set_frozen.json"

POINTER_ACTIONS = {"left_click", "double_click", "triple_click", "right_click", "middle_click", "left_click_drag"}
REPETITIVE_EXCLUDED = {"type", "scroll", "key", "hold_key", "wait", "screenshot", "zoom", "mouse_move"}


@dataclass
class StepObs:
    seq_idx: int
    step_num: int
    args: dict[str, Any]
    img_gray: np.ndarray | None  # uint8 shape (H, W)
    text_summary: str


def load_computer_steps(conv_path: pathlib.Path) -> list[StepObs]:
    """Extract ordered completed `computer` MCP calls with their returned screenshots."""
    steps: list[StepObs] = []
    seq = 0
    for line in conv_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        o = json.loads(line)
        if o.get("type") != "item.completed":
            continue
        it = o.get("item") or {}
        if it.get("type") != "mcp_tool_call" or it.get("tool") != "computer":
            continue
        args = it.get("arguments") or {}
        content = ((it.get("result") or {}).get("content")) or []
        img_gray = None
        texts = []
        step_num = seq
        for c in content:
            if c.get("type") == "image" and img_gray is None:
                raw = base64.b64decode(c["data"])
                im = Image.open(io.BytesIO(raw)).convert("L")
                img_gray = np.asarray(im, dtype=np.uint8)
            elif c.get("type") == "text":
                t = str(c.get("text") or "")
                texts.append(t)
                if "[Current step:" in t:
                    try:
                        part = t.split("[Current step:", 1)[1].split("/", 1)[0].strip()
                        step_num = int(part)
                    except ValueError:
                        pass
        steps.append(StepObs(seq_idx=seq, step_num=step_num, args=args, img_gray=img_gray, text_summary=" | ".join(texts)))
        seq += 1
    return steps


def extract_pointer_event(args: dict[str, Any]) -> tuple[str | None, tuple[int, int] | None, str]:
    """Return (action_family, (x, y), abstention_reason).

    Strict v1 contract: only pure pointer clicks/drags (single or batch of clicks without type/key/scroll).
    """
    if "actions" in args and isinstance(args["actions"], list):
        acts = args["actions"]
        if not acts:
            return None, None, "empty_batch"
        coords = []
        kinds = set()
        for a in acts:
            nm = str(a.get("action") or "")
            if nm in REPETITIVE_EXCLUDED:
                return None, None, f"batch_contains_{nm}"
            if nm not in POINTER_ACTIONS:
                return None, None, f"batch_non_pointer_{nm}"
            c = a.get("coordinate")
            if not (isinstance(c, list) and len(c) == 2):
                return None, None, "missing_coordinate"
            coords.append((int(c[0]), int(c[1])))
            kinds.add(nm)
        # All clicks in batch must target roughly the same area (within 50px)
        x0, y0 = coords[0]
        if any(math.hypot(x - x0, y - y0) > 50 for x, y in coords[1:]):
            return None, None, "batch_multi_region"
        return "pointer_click", coords[-1], ""
    nm = str(args.get("action") or "")
    if nm in REPETITIVE_EXCLUDED:
        return None, None, f"excluded_action_{nm}"
    if nm not in POINTER_ACTIONS:
        return None, None, f"non_pointer_{nm}"
    c = args.get("coordinate")
    if not (isinstance(c, list) and len(c) == 2):
        return None, None, "missing_coordinate"
    return "pointer_click", (int(c[0]), int(c[1])), ""


def frame_diff_metrics(prev_img: np.ndarray, curr_img: np.ndarray, coord: tuple[int, int], roi_half: int = 80) -> tuple[float, float, float]:
    """Return (global_changed_frac, roi_changed_frac, roi_mean_abs_diff)."""
    if prev_img.shape != curr_img.shape:
        return 1.0, 1.0, 255.0
    diff = np.abs(curr_img.astype(np.int16) - prev_img.astype(np.int16))
    # Ignore top 32px OS status bar (clock/indicators) for global diff
    global_region = diff[32:, :]
    global_changed = float((global_region > 10).mean())

    h, w = diff.shape
    cx, cy = coord
    x0, x1 = max(0, cx - roi_half), min(w, cx + roi_half)
    y0, y1 = max(0, cy - roi_half), min(h, cy + roi_half)
    roi = diff[y0:y1, x0:x1]
    if roi.size == 0:
        return global_changed, 1.0, 255.0
    roi_changed = float((roi > 10).mean())
    roi_mad = float(roi.mean())
    return global_changed, roi_changed, roi_mad


def replay_causal_v1(
    steps: list[StepObs],
    *,
    k_repeats: int = 3,
    window: int = 5,
    coord_radius: float = 45.0,
    max_global_changed: float = 0.005,
    max_roi_changed: float = 0.015,
    include_any_repeat_key_or_click: bool = False,
) -> dict[str, Any]:
    """Causal replay: at each step t, inspects only history[0..t]. Fires at most once."""
    recent: list[dict[str, Any]] = []
    abstentions: dict[str, int] = {}

    for i, st in enumerate(steps):
        if i == 0 or st.img_gray is None or steps[i - 1].img_gray is None:
            abstentions["missing_prev_or_curr_img"] = abstentions.get("missing_prev_or_curr_img", 0) + 1
            continue

        if not include_any_repeat_key_or_click:
            fam, coord, ab = extract_pointer_event(st.args)
            if ab:
                abstentions[ab] = abstentions.get(ab, 0) + 1
                recent = [r for r in recent if i - r["i"] < window]
                continue
            g_chg, r_chg, r_mad = frame_diff_metrics(steps[i - 1].img_gray, st.img_gray, coord)
            ev = {"i": i, "step": st.step_num, "fam": fam, "coord": coord, "g_chg": g_chg, "r_chg": r_chg, "r_mad": r_mad, "args": st.args}
            recent.append(ev)
            recent = [r for r in recent if i - r["i"] < window]

            # Check if >= k_repeats events in recent window share the same region and show no visible change
            matching = [
                r for r in recent
                if math.hypot(r["coord"][0] - coord[0], r["coord"][1] - coord[1]) <= coord_radius
                and r["g_chg"] <= max_global_changed
                and r["r_chg"] <= max_roi_changed
            ]
            if len(matching) >= k_repeats:
                return {
                    "triggered": True,
                    "trigger_seq_idx": i,
                    "trigger_step": st.step_num,
                    "total_steps": steps[-1].step_num if steps else 0,
                    "remaining_after_trigger": (steps[-1].step_num - st.step_num) if steps else 0,
                    "matched_steps": [m["step"] for m in matching[-k_repeats:]],
                    "matched_coords": [m["coord"] for m in matching[-k_repeats:]],
                    "g_chgs": [round(m["g_chg"], 5) for m in matching[-k_repeats:]],
                    "r_chgs": [round(m["r_chg"], 5) for m in matching[-k_repeats:]],
                    "abstentions": abstentions,
                }
        else:
            # Diagnostic variant: identical serialized action OR pointer click in same region, with global diff <= thresh
            prev_img, curr_img = steps[i - 1].img_gray, st.img_gray
            if prev_img.shape != curr_img.shape:
                continue
            diff = np.abs(curr_img.astype(np.int16) - prev_img.astype(np.int16))
            g_chg = float((diff[32:, :] > 10).mean())
            sig = json.dumps(st.args, sort_keys=True)
            # Exclude pure screenshot/wait/scroll/type
            nm = str(st.args.get("action") or "")
            if nm in ("screenshot", "wait", "scroll", "type"):
                continue
            ev = {"i": i, "step": st.step_num, "sig": sig, "g_chg": g_chg}
            recent.append(ev)
            recent = [r for r in recent if i - r["i"] < window]
            matching = [r for r in recent if r["sig"] == sig and r["g_chg"] <= max_global_changed]
            if len(matching) >= k_repeats:
                return {
                    "triggered": True,
                    "trigger_seq_idx": i,
                    "trigger_step": st.step_num,
                    "total_steps": steps[-1].step_num if steps else 0,
                    "remaining_after_trigger": (steps[-1].step_num - st.step_num) if steps else 0,
                    "matched_steps": [m["step"] for m in matching[-k_repeats:]],
                    "sig": sig[:120],
                    "g_chgs": [round(m["g_chg"], 5) for m in matching[-k_repeats:]],
                }

    return {
        "triggered": False,
        "total_steps": steps[-1].step_num if steps else 0,
        "abstentions": abstentions,
    }


def main() -> None:
    audit = json.loads(AUDIT_SET_PATH.read_text(encoding="utf-8"))
    calib = audit["calibration"]

    print(f"Loading {len(calib)} CALIBRATION episodes (Verification untouched)...")
    loaded = []
    for ep in calib:
        cpath = REPO_ROOT / ep["rel_run_dir"] / "conversation.jsonl"
        steps = load_computer_steps(cpath)
        loaded.append((ep, steps))

    configs = [
        ("v1_strict_k3_w4_r40_g005", dict(k_repeats=3, window=4, coord_radius=40.0, max_global_changed=0.005, max_roi_changed=0.015)),
        ("v1_strict_k3_w6_r60_g010", dict(k_repeats=3, window=6, coord_radius=60.0, max_global_changed=0.010, max_roi_changed=0.030)),
        ("v1_relaxed_k2_w4_r50_g005", dict(k_repeats=2, window=4, coord_radius=50.0, max_global_changed=0.005, max_roi_changed=0.015)),
        ("diag_exact_any_k3_w5_g005", dict(k_repeats=3, window=5, max_global_changed=0.005, include_any_repeat_key_or_click=True)),
        ("diag_exact_any_k2_w4_g005", dict(k_repeats=2, window=4, max_global_changed=0.005, include_any_repeat_key_or_click=True)),
    ]

    for cname, kw in configs:
        f_hits, s_hits = [], []
        for ep, steps in loaded:
            res = replay_causal_v1(steps, **kw)
            if res["triggered"]:
                rec = (ep["task_id"][:8], ep["app"], ep["run_id"], res["trigger_step"], res["total_steps"], res.get("matched_steps"), res.get("g_chgs"))
                if ep["verdict"] == "FAILURE":
                    f_hits.append(rec)
                else:
                    s_hits.append(rec)
        print(f"\n=== {cname} ===")
        print(f"  CALIB FAILURE triggers: {len(f_hits)}/12 -> {f_hits}")
        print(f"  CALIB SUCCESS triggers: {len(s_hits)}/12 -> {s_hits}")


if __name__ == "__main__":
    main()
