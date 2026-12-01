#!/usr/bin/env python3
"""Pre-register and freeze Block B of A0-clean-H1 no-harm (remaining 60 fresh eligible tasks)."""

from __future__ import annotations

import csv
import hashlib
import json
import pathlib
import random
import sys
from collections import Counter

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT))
from benchmarks.osworld.arms import A0_CLEAN_H1_CARD

CONS_DIR = REPO_ROOT / "benchmarks/osworld/experiments/consolidation_20261126"
H1_DIR = REPO_ROOT / "benchmarks/osworld/experiments/a0_clean_h1_test"
BLKA_DIR = REPO_ROOT / "benchmarks/osworld/experiments/h1_noharm_48"
OUT_DIR = REPO_ROOT / "benchmarks/osworld/experiments/h1_noharm_blockB_60"

EXPECTED_IMAGE = (
    "ghcr.io/longobucco/osworld-ab@sha256:"
    "5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e"
)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    h1_19 = {p["task_id"] for p in json.loads((H1_DIR / "h1_schedule_19x2.json").read_text())["pairs"]}
    blka_48 = {p["task_id"] for p in json.loads((BLKA_DIR / "h1_noharm_schedule_48.json").read_text())["pairs"]}
    osw_ids = {json.loads(l)["id"] for l in (REPO_ROOT / "benchmarks/osworld/data/osworld_verified.jsonl").read_text().splitlines() if l.strip()}

    rem = []
    with (CONS_DIR / "exposure_registry_361.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["in_E1_55"] != "0":
                continue
            if r["exposure_status"] not in ("baseline_only", "unexposed"):
                continue
            if r["task_id"] in h1_19 or r["task_id"] in blka_48:
                continue
            assert r["task_id"] in osw_ids
            rem.append(r)

    assert len(rem) == 60, f"Expected 60 remaining fresh tasks, got {len(rem)}"
    rng = random.Random(20261201)
    rem.sort(key=lambda r: r["task_id"])
    rng.shuffle(rem)
    gflip = rng.choice([0, 1])

    pairs = []
    for idx, r in enumerate(rem, 1):
        is_ab = (idx + gflip) % 2 == 0
        pairs.append({
            "pair_index": idx,
            "block_id": ((idx - 1) // 6) + 1,
            "task_id": r["task_id"],
            "app": r["app"],
            "mechanism_stratum": r["mechanism_stratum"],
            "exposure_status": r["exposure_status"],
            "infeasible_flag": int(r["infeasible_flag"]),
            "arm_order": ["A0-pkgfix3", "A0-clean-H1"] if is_ab else ["A0-clean-H1", "A0-pkgfix3"],
            "order_code": "AB" if is_ab else "BA",
        })

    assert sum(1 for p in pairs if p["order_code"] == "AB") == 30
    assert sum(1 for p in pairs if p["order_code"] == "BA") == 30

    sched = {
        "schema_version": "1.0",
        "seed": 20261201,
        "n_tasks": 60,
        "reps_per_task": 1,
        "total_pairs": 60,
        "total_base_runs": 120,
        "max_relaunches": 12,
        "balance_counts": {"AB": 30, "BA": 30},
        "allocation_by_app": dict(sorted(Counter(p["app"] for p in pairs).items())),
        "pairs": pairs,
    }
    (OUT_DIR / "h1_noharm_blockB_schedule_60.json").write_text(json.dumps(sched, indent=2) + "\n", encoding="utf-8")

    proto = {
        "protocol_id": "a0_clean_h1_noharm_blockB_60_v1",
        "frozen_utc": "2026-12-01T03:55:00+00:00",
        "status": "PRE-REGISTERED_OFFLINE_PENDING_APPROVAL",
        "last_run_deadline": "2026-12-10T23:59:00+01:00",
        "arm_addendum_sha256": hashlib.sha256(A0_CLEAN_H1_CARD.encode("utf-8")).hexdigest(),
        "guest_image": EXPECTED_IMAGE,
        "suffix": "pkgfix3c",
        "design": {
            "n_tasks": 60,
            "e1_overlap": 0,
            "design_overlap": 0,
            "h1_19_overlap": 0,
            "blockA_48_overlap": 0,
            "reps_per_task": 1,
            "balance": "30 AB / 30 BA",
            "inherits_amendments": ["AMENDMENT_1_CONTAMINATION_RULE", "AMENDMENT_2_429_AND_RELAUNCH_RULE"],
        },
        "pooled_AB_analysis": {
            "primary_non_inferiority": "Pooled Block A + Block B paired pass-rate difference (H1 - A0): non-inferiority established iff lower 95% CI bound > -0.10 (-10 pp).",
            "e1_launch_gate": "Pooled A+B point estimate >= -0.05 (-5 pp) AND explicit user approval.",
            "secondary_endpoint": "Pooled paired tool-surface violation rate (H1 - A0).",
            "transparency_note": "Block A (46/48 valid pairs) completed and was reported in commit c25cd28 before Block B was queued; Block B remains 100% unexecuted.",
        },
    }
    (OUT_DIR / "protocol_h1_noharm_blockB_frozen.json").write_text(json.dumps(proto, indent=2) + "\n", encoding="utf-8")
    print("BLOCK_B_ALLOC:", sched["allocation_by_app"])


if __name__ == "__main__":
    main()
