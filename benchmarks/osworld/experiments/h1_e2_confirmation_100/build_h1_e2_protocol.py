#!/usr/bin/env python3
"""Build and freeze the E2 (5 x 20 = 100 pairs) confirmatory protocol and schedule."""
from __future__ import annotations

import collections
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT_DIR = Path(__file__).resolve().parent
REG_PATH = ROOT / "benchmarks/osworld/experiments/consolidation_20261126/exposure_registry_361.csv"

USED_SCHEDULES = [
    ROOT / "benchmarks/osworld/experiments/h1_noharm_48/h1_noharm_schedule_48.json",
    ROOT / "benchmarks/osworld/experiments/h1_noharm_blockB_60/h1_noharm_blockB_schedule_60.json",
    ROOT / "benchmarks/osworld/experiments/h1_e1_confirmation_55/h1_e1_schedule_55.json",
    ROOT / "benchmarks/osworld/experiments/a0_clean_h1_test/h1_schedule_19x2.json",
    ROOT / "benchmarks/osworld/experiments/e1card2_mech_test/phase1_schedule_34.json",
]

SEED = 20261203
N_BLOCKS = 5
BLOCK_SIZE = 20
N_PAIRS = N_BLOCKS * BLOCK_SIZE


def extract_tids(p: Path) -> set[str]:
    d = json.loads(p.read_text())
    if isinstance(d, dict):
        d = d.get("schedule") or d.get("pairs") or d.get("tasks") or []
    return {x["task_id"] for x in d}


def main() -> int:
    reg = list(csv.DictReader(REG_PATH.open()))
    used: set[str] = set()
    for sp in USED_SCHEDULES:
        used |= extract_tids(sp)

    pool = [r for r in reg if r["task_id"] not in used]
    assert len(pool) >= N_PAIRS, f"Pool too small: {len(pool)} < {N_PAIRS}"

    rng = random.Random(SEED)
    by_app: dict[str, list[dict]] = collections.defaultdict(list)
    for r in pool:
        by_app[r["app"]].append(r)
    for app in by_app:
        rng.shuffle(by_app[app])

    # Proportional stratified allocation (Hamilton / largest remainder)
    total_pool = len(pool)
    exact = {app: len(rows) * N_PAIRS / total_pool for app, rows in by_app.items()}
    alloc = {app: int(exact[app]) for app in by_app}
    rem = N_PAIRS - sum(alloc.values())
    for app in sorted(by_app.keys(), key=lambda a: (exact[a] - alloc[a], a), reverse=True)[:rem]:
        alloc[app] += 1

    selected: list[dict] = []
    for app in sorted(alloc.keys()):
        selected.extend(by_app[app][: alloc[app]])
    assert len(selected) == N_PAIRS

    rng.shuffle(selected)

    schedule = []
    for b in range(N_BLOCKS):
        orders = ["AB"] * (BLOCK_SIZE // 2) + ["BA"] * (BLOCK_SIZE // 2)
        rng.shuffle(orders)
        for j in range(BLOCK_SIZE):
            idx = b * BLOCK_SIZE + j
            r = selected[idx]
            order = orders[j]
            arms = ["A0-pkgfix3", "A0-clean-H1"] if order == "AB" else ["A0-clean-H1", "A0-pkgfix3"]
            schedule.append(
                {
                    "pair_index": idx + 1,
                    "block_index": b + 1,
                    "task_id": r["task_id"],
                    "app": r["app"],
                    "infeasible_flag": int(r.get("infeasible_flag", 0)),
                    "order": order,
                    "arms": arms,
                }
            )

    (OUT_DIR / "h1_e2_schedule_100.json").write_text(json.dumps(schedule, indent=2) + "\n")

    protocol = {
        "protocol_id": "a0_clean_h1_e2_confirmation_100_v1",
        "frozen_utc": "2026-12-03T17:06:00+00:00",
        "status": "PRE-REGISTERED_OFFLINE_NOT_AUTHORIZED_TO_LAUNCH",
        "seed": SEED,
        "pool_unused_before_e2": len(pool),
        "n_blocks": N_BLOCKS,
        "block_size": BLOCK_SIZE,
        "n_pairs": N_PAIRS,
        "app_allocation": alloc,
        "hard_stop_cet": "2026-12-06T18:00:00+01:00",
        "last_run_deadline": "2026-12-10T23:59:00+01:00",
        "arm_addendum_sha256": "2258340013c26fc89d00fb546e34cd6680d0177e479a02f440a8864ef68257e2",
        "guest_image": "ghcr.io/longobucco/osworld-ab@sha256:5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e",
        "suffix": "pkgfix3c",
        "design": {
            "n_tasks": N_PAIRS,
            "blocks": "5 blocks x 20 pairs (10 AB / 10 BA per block)",
            "reps_per_task": 1,
            "account": "gpt1 (stop if residual_pct < 25%, i.e., used_pct > 75%)",
        },
        "endpoints": {
            "primary": "Paired official pass-rate difference (A0-clean-H1 - A0-pkgfix3) and 95% CI on completed E2 blocks (non-inferiority margin -10 pp).",
            "secondary": "Paired tool-surface violation rate, complete-cost API-eq overhead, and Delta_FD.",
        },
        "stop_rules": {
            "429_burst": "2 consecutive or >=3 in 10 episodes (60/120/300s cooldown)",
            "quota": "Stop if gpt1 residual_pct < 25% (used_pct > 75%)",
            "time_cutoff": "Stop at 2026-12-06 18:00 CET; analyze completed 20-pair blocks only",
            "no_interim_peeking": "Zero intermediate outcome analyses before final stop",
        },
        "cli_substudy_exploratory": {
            "status": "0/55 E1 tasks matched 'command line|terminal|shell' in instruction; 0 runs required.",
        },
    }
    (OUT_DIR / "protocol_h1_e2_frozen.json").write_text(json.dumps(protocol, indent=2) + "\n")
    print(f"Generated E2: {N_PAIRS} pairs from {len(pool)} unused tasks. Apps={alloc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
