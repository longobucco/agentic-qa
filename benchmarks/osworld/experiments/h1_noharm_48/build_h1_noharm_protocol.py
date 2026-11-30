#!/usr/bin/env python3
"""Build frozen pre-registration and stratified 48-task fresh schedule for A0-clean-H1 no-harm.

Constraints:
- 48 fresh tasks (exposure_status in {baseline_only, unexposed}), non-E1, non-design,
  NOT among the 19 H1 historical-violation tasks.
- Stratified proportionally by application with declared seed = 20261130.
- 1 repetition, exact balanced AB/BA order (24 AB / 24 BA).
- All 48 UUIDs verified against osworld_verified.jsonl.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import pathlib
import random
import sys
from collections import Counter, defaultdict

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT))

from benchmarks.osworld.arms import A0_CLEAN_H1_CARD

CONS_DIR = REPO_ROOT / "benchmarks/osworld/experiments/consolidation_20261126"
H1_DIR = REPO_ROOT / "benchmarks/osworld/experiments/a0_clean_h1_test"
OUT_DIR = REPO_ROOT / "benchmarks/osworld/experiments/h1_noharm_48"

EXPECTED_IMAGE = (
    "ghcr.io/longobucco/osworld-ab@sha256:"
    "5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e"
)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    h1_sched = json.loads((H1_DIR / "h1_schedule_19x2.json").read_text(encoding="utf-8"))
    h1_19_ids = {p["task_id"] for p in h1_sched["pairs"]}
    assert len(h1_19_ids) == 19

    osw_ids = {
        json.loads(l)["id"]
        for l in (REPO_ROOT / "benchmarks/osworld/data/osworld_verified.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    }

    pool_by_app: dict[str, list[dict]] = defaultdict(list)
    with (CONS_DIR / "exposure_registry_361.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["in_E1_55"] != "0":
                continue
            if r["exposure_status"] not in ("baseline_only", "unexposed"):
                continue
            if r["task_id"] in h1_19_ids:
                continue
            assert r["task_id"] in osw_ids
            pool_by_app[r["app"]].append(r)

    total_pool = sum(len(v) for v in pool_by_app.values())
    assert total_pool >= 48

    # Proportional stratified allocation (Hamilton / largest-remainder method) to sum to 48
    exact_quotas = {app: 48.0 * len(v) / total_pool for app, v in pool_by_app.items()}
    alloc = {app: int(math.floor(q)) for app, q in exact_quotas.items()}
    rem = 48 - sum(alloc.values())
    by_frac = sorted(exact_quotas.keys(), key=lambda a: (-(exact_quotas[a] - alloc[a]), a))
    for app in by_frac[:rem]:
        alloc[app] += 1
    assert sum(alloc.values()) == 48

    rng = random.Random(20261130)
    selected = []
    for app in sorted(pool_by_app.keys()):
        k = alloc[app]
        if k == 0:
            continue
        cands = sorted(pool_by_app[app], key=lambda r: r["task_id"])
        rng.shuffle(cands)
        selected.extend(cands[:k])

    assert len(selected) == 48
    rng.shuffle(selected)

    global_flip = rng.choice([0, 1])
    pairs = []
    for idx, r in enumerate(selected, 1):
        is_ab = (idx + global_flip) % 2 == 0
        order = ["A0-pkgfix3", "A0-clean-H1"] if is_ab else ["A0-clean-H1", "A0-pkgfix3"]
        pairs.append({
            "pair_index": idx,
            "block_id": ((idx - 1) // 6) + 1,
            "task_id": r["task_id"],
            "app": r["app"],
            "mechanism_stratum": r["mechanism_stratum"],
            "exposure_status": r["exposure_status"],
            "infeasible_flag": int(r["infeasible_flag"]),
            "arm_order": order,
            "order_code": "AB" if is_ab else "BA",
        })

    assert sum(1 for p in pairs if p["order_code"] == "AB") == 24
    assert sum(1 for p in pairs if p["order_code"] == "BA") == 24
    assert len({p["task_id"] for p in pairs} & h1_19_ids) == 0

    sched_obj = {
        "schema_version": "1.0",
        "seed": 20261130,
        "n_tasks": 48,
        "reps_per_task": 1,
        "total_pairs": 48,
        "total_base_runs": 96,
        "max_relaunches": 6,
        "block_size_pairs": 6,
        "checkpoint_after_pair": 24,
        "balance_counts": {"AB": 24, "BA": 24},
        "eligible_pool_total": total_pool,
        "allocation_by_app": dict(sorted(Counter(p["app"] for p in pairs).items())),
        "pairs": pairs,
    }
    (OUT_DIR / "h1_noharm_schedule_48.json").write_text(json.dumps(sched_obj, indent=2) + "\n", encoding="utf-8")

    h1_sha256 = hashlib.sha256(A0_CLEAN_H1_CARD.encode("utf-8")).hexdigest()
    arms_py_sha256 = hashlib.sha256((REPO_ROOT / "benchmarks/osworld/arms.py").read_bytes()).hexdigest()

    protocol = {
        "protocol_id": "a0_clean_h1_noharm_48_v1",
        "frozen_utc": "2026-11-30T11:50:00+00:00",
        "arm_definition": {
            "control": {"name": "A0-pkgfix3", "OSW_ASTRA_ARM": "", "arm_addendum_sha256": None},
            "treatment": {
                "name": "A0-clean-H1",
                "OSW_ASTRA_ARM": "a0_clean_h1",
                "arm_addendum_sha256": h1_sha256,
                "arms_py_sha256": arms_py_sha256,
            },
            "guest_image": EXPECTED_IMAGE,
            "suffix": "pkgfix3c",
        },
        "design": {
            "n_tasks": 48,
            "fresh_only": True,
            "e1_overlap": 0,
            "design_overlap": 0,
            "h1_19_overlap": 0,
            "stratification": "Proportional by application (Hamilton method, seed=20261130)",
            "reps_per_task": 1,
            "balance": "24 AB / 24 BA",
            "checkpoint_after_pair": 24,
        },
        "endpoints": {
            "primary_no_harm": "Paired pass-rate difference (H1 - A0) and regression count c on 48 fresh tasks (no-harm screen; stop if >= 5 net regressions or Delta_FD >= +2).",
            "secondary_violations": "Paired tool-surface violation rate per run (H1 - A0) on fresh non-violation-selected tasks.",
            "secondary_cost": "Complete-cost API-eq overhead % (comparison unit only) and gpt1 weekly quota %.",
        },
        "quota_policy": {
            "account": "gpt1 (prolite weekly subscription quota only)",
            "hard_stop_rule": "STOP if active_used_pct + block_reserve_pct > 77.0% (6-pair block reserve = 3.0%, per-pair reserve = 0.5%).",
            "week_used_none_rule": "NEVER treated as unlimited; abort if active_used_pct is None.",
            "reset_handling": "Detects reset_at change (15:52 CET weekly reset), logs quota_window_reset event to h1_noharm_quota_register.jsonl, and evaluates the new window reading against the same <= 77% rule.",
        },
    }
    (OUT_DIR / "protocol_h1_noharm_frozen.json").write_text(json.dumps(protocol, indent=2) + "\n", encoding="utf-8")
    print("ALLOC_BY_APP:", sched_obj["allocation_by_app"])
    print("ELIGIBLE_POOL:", total_pool)


if __name__ == "__main__":
    main()
