#!/usr/bin/env python3
"""Pre-register and freeze E1 Confirmation (55 E1 tasks: A0-pkgfix3 vs A0-clean-H1, 1 rep, AB/BA).

Strictly offline: reads ONLY task UUIDs from insieme_conferma.json (zero trajectory access).
NOT launched; requires pooled A+B point estimate >= -5 pp AND explicit user approval.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import random
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT))
from benchmarks.osworld.arms import A0_CLEAN_H1_CARD

DOSSIER = REPO_ROOT / "docs/campaign_analysis/dossier_neon_20261124"
OUT_DIR = REPO_ROOT / "benchmarks/osworld/experiments/h1_e1_confirmation_55"

EXPECTED_IMAGE = (
    "ghcr.io/longobucco/osworld-ab@sha256:"
    "5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e"
)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    e1_raw = json.loads((DOSSIER / "campioni/insieme_conferma.json").read_text(encoding="utf-8"))
    e1_ids = sorted({t["task_id"] if isinstance(t, dict) else t for t in e1_raw["task"]})
    assert len(e1_ids) == 55

    osw_ids = {json.loads(l)["id"] for l in (REPO_ROOT / "benchmarks/osworld/data/osworld_verified.jsonl").read_text().splitlines() if l.strip()}
    assert all(t in osw_ids for t in e1_ids)

    rng = random.Random(20261201)
    shuffled = list(e1_ids)
    rng.shuffle(shuffled)
    gflip = rng.choice([0, 1])

    pairs = []
    for idx, tid in enumerate(shuffled, 1):
        is_ab = (idx + gflip) % 2 == 0
        pairs.append({
            "pair_index": idx,
            "block_id": ((idx - 1) // 6) + 1,
            "task_id": tid,
            "arm_order": ["A0-pkgfix3", "A0-clean-H1"] if is_ab else ["A0-clean-H1", "A0-pkgfix3"],
            "order_code": "AB" if is_ab else "BA",
        })

    n_ab = sum(1 for p in pairs if p["order_code"] == "AB")
    n_ba = sum(1 for p in pairs if p["order_code"] == "BA")
    assert abs(n_ab - n_ba) == 1

    sched = {
        "schema_version": "1.0",
        "seed": 20261201,
        "n_tasks": 55,
        "reps_per_task": 1,
        "total_pairs": 55,
        "total_base_runs": 110,
        "max_relaunches": 12,
        "balance_counts": {"AB": n_ab, "BA": n_ba},
        "pairs": pairs,
    }
    (OUT_DIR / "h1_e1_schedule_55.json").write_text(json.dumps(sched, indent=2) + "\n", encoding="utf-8")

    proto = {
        "protocol_id": "a0_clean_h1_e1_confirmation_55_v1",
        "frozen_utc": "2026-12-01T03:55:00+00:00",
        "status": "PRE-REGISTERED_OFFLINE_NOT_AUTHORIZED_TO_LAUNCH",
        "last_run_deadline": "2026-12-10T23:59:00+01:00",
        "launch_gate": "Pooled A+B no-harm point estimate >= -0.05 (-5 pp) AND explicit user launch approval.",
        "arm_addendum_sha256": hashlib.sha256(A0_CLEAN_H1_CARD.encode("utf-8")).hexdigest(),
        "guest_image": EXPECTED_IMAGE,
        "suffix": "pkgfix3c",
        "design": {
            "n_tasks": 55,
            "reps_per_task": 1,
            "balance": f"{n_ab} AB / {n_ba} BA",
            "account": "gpt1 (stop if used_pct + block_reserve > 77%)",
        },
        "endpoints": {
            "primary": "Paired official pass-rate difference (A0-clean-H1 - A0-pkgfix3) and 95% CI on 55 E1 confirmation tasks.",
            "secondary": "Paired tool-surface violation rate, complete-cost API-eq overhead, and Delta_FD.",
        },
    }
    (OUT_DIR / "protocol_h1_e1_frozen.json").write_text(json.dumps(proto, indent=2) + "\n", encoding="utf-8")
    print(f"E1_SCHEDULE_55_FROZEN: AB={n_ab}, BA={n_ba}")


if __name__ == "__main__":
    main()
