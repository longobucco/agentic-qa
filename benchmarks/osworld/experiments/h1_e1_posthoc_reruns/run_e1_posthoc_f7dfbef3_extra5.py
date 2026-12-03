#!/usr/bin/env python3
"""
Additional 5+5 Post-Hoc Exploratory Reruns for f7dfbef3-7697-431c-883a-db8583a4e4f9 (slots run_7..run_11).

STRICTLY EXPLORATORY POST-HOC:
  - Does NOT replace, alter, or pool with the primary E1 confirmation outcome (55/55).
  - Uses the exact frozen E1 worktree/package (0f2dd5d, pkgfix3c, A0-clean-H1 sha256=22583400...).
  - Serial execution: 1 run at a time, 5+5 runs (10 base runs total, tagged posthoc_exploratory=true).
  - Hard limits:
      * gpt1 only, STOP if residual_pct < 69.0%
      * Hard deadline STOP: 2026-12-06 18:00:00 CET (2026-12-06T17:00:00Z)
      * Same 429 burst stop (2 consec or >=3/10), 60/120/300s cooldown, max 4 infra relaunches.
  - Reports cumulative 10+10 exploratory + 1+1 original E1 on completion.
"""
from __future__ import annotations

import datetime
import json
import pathlib
import time
from collections import deque

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
import sys
sys.path.insert(0, str(REPO_ROOT))

from benchmarks.osworld.experiments.h1_e1_posthoc_reruns.run_e1_posthoc_reruns_symmetric import (
    COOLDOWN_429_STEPS_S,
    DEADLINE_UTC,
    MIN_RESIDUAL_PCT,
    append_jsonl,
    probe_gpt1_quota,
    run_one,
    utc_now,
)

EXP_DIR = pathlib.Path(__file__).resolve().parent
MANIFEST_PATH = EXP_DIR / "e1_posthoc_f7dfbef3_extra5_manifest.jsonl"
SYM_MANIFEST = EXP_DIR / "e1_posthoc_symmetric_manifest.jsonl"
E1_MANIFEST = REPO_ROOT / "benchmarks/osworld/experiments/h1_e1_confirmation_55/h1_e1_manifest.jsonl"
SUMMARY_JSON = EXP_DIR / "e1_posthoc_f7dfbef3_cum10_summary.json"

TASK_ID = "f7dfbef3-7697-431c-883a-db8583a4e4f9"
N_EXTRA_REPS = 5
MAX_RELAUNCHES = 4


def main() -> int:
    append_jsonl(
        MANIFEST_PATH,
        {
            "event": "posthoc_extra5_start",
            "posthoc_exploratory": True,
            "utc": utc_now(),
            "task_id": TASK_ID,
            "n_reps_per_arm": N_EXTRA_REPS,
            "slots": "run_7..run_11",
            "min_residual_pct": MIN_RESIDUAL_PCT,
            "deadline_utc": DEADLINE_UTC.isoformat(),
        },
    )

    next_slot = {"A0-pkgfix3": 7, "A0-clean-H1": 7}
    relaunches = 0
    consec_429 = 0
    win10 = deque(maxlen=10)
    extra_res = {"A0-pkgfix3": [], "A0-clean-H1": []}

    for rep in range(1, N_EXTRA_REPS + 1):
        order = ("A0-pkgfix3", "A0-clean-H1") if rep % 2 == 1 else ("A0-clean-H1", "A0-pkgfix3")
        for arm in order:
            if datetime.datetime.now(datetime.timezone.utc) >= DEADLINE_UTC:
                append_jsonl(MANIFEST_PATH, {"event": "STOP_DEADLINE", "utc": utc_now()})
                return 3
            q = probe_gpt1_quota(f"f7df_extra_rep{rep}_{arm}")
            if q["residual_pct"] < MIN_RESIDUAL_PCT:
                append_jsonl(MANIFEST_PATH, {"event": "STOP_QUOTA_LIMIT", "utc": utc_now(), "residual_pct": q["residual_pct"]})
                return 2
            done_arm = False
            for attempt in (1, 2):
                is_rel = attempt == 2
                if is_rel:
                    if relaunches >= MAX_RELAUNCHES:
                        break
                    relaunches += 1
                slot = next_slot[arm]
                next_slot[arm] += 1
                ok, rec = run_one(TASK_ID, rep + 5, arm, slot, is_rel)
                append_jsonl(MANIFEST_PATH, rec)
                if rec["harness_dirty"] or not rec["image_ok"]:
                    append_jsonl(MANIFEST_PATH, {"event": "STOP_INFRA_DEFECT", "utc": utc_now(), "rec": rec})
                    return 4
                if rec["is_429"]:
                    consec_429 += 1
                    win10.append(1)
                    if consec_429 >= 2 or sum(win10) >= 3:
                        append_jsonl(MANIFEST_PATH, {"event": "STOP_429_BURST", "utc": utc_now()})
                        return 9
                    time.sleep(COOLDOWN_429_STEPS_S[min(consec_429 - 1, len(COOLDOWN_429_STEPS_S) - 1)])
                else:
                    consec_429 = 0
                    win10.append(0)
                if ok:
                    extra_res[arm].append({"verdict": rec["verdict"], "viol": rec["is_tool_surface_violation"]})
                    done_arm = True
                    break
            if not done_arm:
                extra_res[arm].append({"verdict": "INVALID", "viol": False})

    # Compute cumulative 10+10 exploratory + 1+1 original E1
    cum = {"original_E1": {"A0-pkgfix3": [], "A0-clean-H1": []}, "exploratory_10x10": {"A0-pkgfix3": [], "A0-clean-H1": []}}
    for line in E1_MANIFEST.read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("event") == "episode_done" and r.get("is_valid") and r.get("task_id") == TASK_ID:
            cum["original_E1"][r["arm"]].append({"verdict": r["verdict"], "viol": bool(r.get("is_tool_surface_violation"))})
    for line in SYM_MANIFEST.read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("event") == "episode_done" and r.get("is_valid") and r.get("task_id") == TASK_ID:
            cum["exploratory_10x10"][r["arm"]].append({"verdict": r["verdict"], "viol": bool(r.get("is_tool_surface_violation"))})
    for arm in ("A0-pkgfix3", "A0-clean-H1"):
        cum["exploratory_10x10"][arm].extend(extra_res[arm])

    q_end = probe_gpt1_quota("posthoc_extra5_end")
    summary = {
        "posthoc_exploratory": True,
        "generated_utc": utc_now(),
        "task_id": TASK_ID,
        "note": "STRICTLY EXPLORATORY POST-HOC: does NOT replace or modify primary E1 (55/55) outcome.",
        "extra_5x5": extra_res,
        "cumulative": cum,
        "end_quota": q_end,
    }
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("CUM10_SUMMARY:", json.dumps(summary), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
