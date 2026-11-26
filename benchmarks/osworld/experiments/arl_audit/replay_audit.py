#!/usr/bin/env python3
"""Causal replay of ARL detector variants on Calibration Set (for threshold freeze)
and blind Verification Set (disjoint tasks, zero E1 overlap).

Strictly causal: at each step t, the detector only receives actions[0..t] and images[0..t].
"""

from __future__ import annotations

import json
import math
import pathlib
from typing import Any

import numpy as np

from benchmarks.osworld.experiments.arl_audit.calibrate_arl import (
    AUDIT_DIR,
    AUDIT_SET_PATH,
    POINTER_ACTIONS,
    REPO_ROOT,
    StepObs,
    frame_diff_metrics,
    load_computer_steps,
)


def extract_pointer_allowing_wait(args: dict[str, Any]) -> tuple[str | None, tuple[int, int] | None, str]:
    """Like v1 strict pointer extraction, but permits `wait` inside a click batch (e.g. left_click+wait)."""
    if "actions" in args and isinstance(args["actions"], list):
        acts = [a for a in args["actions"] if str(a.get("action") or "") != "wait"]
        if not acts:
            return None, None, "only_wait"
        coords = []
        for a in acts:
            nm = str(a.get("action") or "")
            if nm not in POINTER_ACTIONS:
                return None, None, f"batch_contains_{nm}"
            c = a.get("coordinate")
            if not (isinstance(c, list) and len(c) == 2):
                return None, None, "missing_coordinate"
            coords.append((int(c[0]), int(c[1])))
        x0, y0 = coords[0]
        if any(math.hypot(x - x0, y - y0) > 50 for x, y in coords[1:]):
            return None, None, "batch_multi_region"
        return "pointer_click", coords[-1], ""
    nm = str(args.get("action") or "")
    if nm not in POINTER_ACTIONS:
        return None, None, f"non_pointer_{nm}"
    c = args.get("coordinate")
    if not (isinstance(c, list) and len(c) == 2):
        return None, None, "missing_coordinate"
    return "pointer_click", (int(c[0]), int(c[1])), ""


def is_passive_or_typing_scroll(args: dict[str, Any]) -> bool:
    """Return True if call is purely screenshot, wait, scroll, or typing/saving (excluded from stall trigger)."""
    if "actions" in args and isinstance(args["actions"], list):
        names = [str(a.get("action") or "") for a in args["actions"]]
        if all(n in ("screenshot", "wait", "scroll", "zoom", "mouse_move") for n in names):
            return True
        if any(n == "type" for n in names):
            return True
        # Exclude ctrl+s saves
        for a in args["actions"]:
            if a.get("action") == "key" and str(a.get("text") or "").lower() in ("ctrl+s", "control+s"):
                return True
        return False
    nm = str(args.get("action") or "")
    if nm in ("screenshot", "wait", "scroll", "zoom", "mouse_move", "type"):
        return True
    if nm == "key" and str(args.get("text") or "").lower() in ("ctrl+s", "control+s"):
        return True
    return False


def replay_detector(steps: list[StepObs], mode: str) -> dict[str, Any]:
    """Run one causal detector mode over steps[0..T-1], firing at most once.

    Modes:
    - 'A_pointer_k3_w5': 3 pointer clicks (allowing wait in batch) within 50px in 5-step window,
      with g_chg <= 0.008 and roi_chg <= 0.020.
    - 'B_pointer_k2_w4': 2 pointer clicks (allowing wait in batch) within 50px in 4-step window,
      with g_chg <= 0.005 and roi_chg <= 0.015.
    - 'C_no_change_streak_k3': 3 consecutive active (non-type/non-scroll/non-wait/non-screenshot/non-ctrl+s)
      steps with g_chg <= 0.001 (desktop visually frozen across 3 active commands).
    """
    recent: list[dict[str, Any]] = []
    streak: list[dict[str, Any]] = []
    total_steps = steps[-1].step_num if steps else 0

    for i, st in enumerate(steps):
        if i == 0 or st.img_gray is None or steps[i - 1].img_gray is None:
            streak.clear()
            continue
        if st.img_gray.shape != steps[i - 1].img_gray.shape:
            streak.clear()
            continue
        # Leave >= 2 steps remaining in budget
        if st.step_num >= 98:
            continue

        if mode in ("A_pointer_k3_w5", "B_pointer_k2_w4"):
            k_req = 3 if mode == "A_pointer_k3_w5" else 2
            win = 5 if mode == "A_pointer_k3_w5" else 4
            g_max = 0.008 if mode == "A_pointer_k3_w5" else 0.005
            r_max = 0.020 if mode == "A_pointer_k3_w5" else 0.015

            fam, coord, ab = extract_pointer_allowing_wait(st.args)
            if ab:
                recent = [r for r in recent if i - r["i"] < win]
                continue
            g_chg, r_chg, r_mad = frame_diff_metrics(steps[i - 1].img_gray, st.img_gray, coord)
            ev = {"i": i, "step": st.step_num, "coord": coord, "g_chg": g_chg, "r_chg": r_chg, "args": st.args}
            recent.append(ev)
            recent = [r for r in recent if i - r["i"] < win]
            matched = [
                r for r in recent
                if math.hypot(r["coord"][0] - coord[0], r["coord"][1] - coord[1]) <= 50.0
                and r["g_chg"] <= g_max
                and r["r_chg"] <= r_max
            ]
            if len(matched) >= k_req:
                return {
                    "triggered": True,
                    "trigger_step": st.step_num,
                    "total_steps": total_steps,
                    "matched_steps": [m["step"] for m in matched[-k_req:]],
                    "matched_coords": [m["coord"] for m in matched[-k_req:]],
                    "g_chgs": [round(m["g_chg"], 5) for m in matched[-k_req:]],
                    "r_chgs": [round(m["r_chg"], 5) for m in matched[-k_req:]],
                }

        elif mode == "C_no_change_streak_k3":
            if is_passive_or_typing_scroll(st.args):
                # Do not reset on screenshot/wait? Actually wait/screenshot shouldn't count as active action;
                # reset on typing/scroll because user is making progress.
                nm = str(st.args.get("action") or "")
                if nm not in ("screenshot", "wait"):
                    streak.clear()
                continue
            diff = np.abs(st.img_gray.astype(np.int16) - steps[i - 1].img_gray.astype(np.int16))
            g_chg = float((diff[32:, :] > 10).mean())
            if g_chg <= 0.001:
                streak.append({"i": i, "step": st.step_num, "g_chg": round(g_chg, 5), "args": st.args})
                if len(streak) >= 3:
                    return {
                        "triggered": True,
                        "trigger_step": st.step_num,
                        "total_steps": total_steps,
                        "matched_steps": [m["step"] for m in streak[-3:]],
                        "g_chgs": [m["g_chg"] for m in streak[-3:]],
                        "matched_args": [m["args"] for m in streak[-3:]],
                    }
            else:
                streak.clear()

    return {"triggered": False, "total_steps": total_steps}


def run_split(split_name: str, episodes: list[dict]) -> dict[str, Any]:
    modes = ["A_pointer_k3_w5", "B_pointer_k2_w4", "C_no_change_streak_k3"]
    loaded = [(ep, load_computer_steps(REPO_ROOT / ep["rel_run_dir"] / "conversation.jsonl")) for ep in episodes]
    results: dict[str, Any] = {}
    for mode in modes:
        hits = []
        for ep, steps in loaded:
            res = replay_detector(steps, mode)
            if res["triggered"]:
                hits.append({
                    "task_id": ep["task_id"],
                    "app": ep["app"],
                    "verdict": ep["verdict"],
                    "run_id": ep["run_id"],
                    "exposure_source": ep["exposure_source"],
                    "pair_role": ep["pair_role"],
                    "rel_run_dir": ep["rel_run_dir"],
                    **res,
                })
        results[mode] = {
            "fail_triggers": sum(1 for h in hits if h["verdict"] == "FAILURE"),
            "succ_triggers": sum(1 for h in hits if h["verdict"] == "SUCCESS"),
            "hits": hits,
        }
    return results


def main() -> None:
    audit = json.loads(AUDIT_SET_PATH.read_text(encoding="utf-8"))
    out = {
        "calibration": run_split("calibration", audit["calibration"]),
        "verification": run_split("verification", audit["verification"]),
    }
    out_path = AUDIT_DIR / "replay_results.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    for split in ("calibration", "verification"):
        print(f"\n================ {split.upper()} (12 FAIL / 12 SUCC) ================")
        for mode, d in out[split].items():
            print(f"  {mode}: FAIL={d['fail_triggers']}/12, SUCC={d['succ_triggers']}/12")
            for h in d["hits"]:
                print(f"    [{h['verdict']:7s}] {h['task_id'][:8]} ({h['app']:18s}, {h['run_id']}) @ step {h['trigger_step']}/{h['total_steps']} matched={h['matched_steps']} g_chgs={h['g_chgs']}")


if __name__ == "__main__":
    main()
