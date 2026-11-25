#!/usr/bin/env python3
"""Build 269-task population and stratified focused screening sample (seed=20261125)."""

from __future__ import annotations

import json
import pathlib
import random
from collections import Counter, defaultdict

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
OUT_DIR = REPO_ROOT / "benchmarks/osworld/experiments/pilot_3arms"
ELIG_297 = OUT_DIR / "eligible_population_297.json"
B1_MANIFEST = OUT_DIR / "screening_block1_manifest.jsonl"
B2_MANIFEST = OUT_DIR / "screening_block2_manifest.jsonl"
BASELINE_DIR = REPO_ROOT / "benchmarks/osworld/results/_baseline_astra_new"

SEED = 20261125


def classify_margin(succ: int, valid: int) -> str:
    if valid == 0:
        return "other_unrated"
    r = succ / valid
    if 0.20 < r < 0.80:
        return "mixed"
    if r <= 0.20:
        return "persistent_fail"
    return "other_passing"


def main() -> None:
    elig297 = json.loads(ELIG_297.read_text())["tasks"]
    executed_ids = set()
    for mp in (B1_MANIFEST, B2_MANIFEST):
        for l in mp.read_text().splitlines():
            if l.strip():
                o = json.loads(l)
                if o.get("event") == "episode_done":
                    executed_ids.add(o["task_id"])

    assert len(executed_ids) == 28, f"Expected 28 executed, got {len(executed_ids)}"
    pop269 = [t for t in elig297 if t["task_id"] not in executed_ids]
    assert len(pop269) == 269, f"Expected 269, got {len(pop269)}"

    # Load historical pkgfix2 verdicts from dossier dati/task.csv (no trajectories)
    import csv
    task_csv = REPO_ROOT / "docs/campaign_analysis/dossier_neon_20261124/dati/task.csv"
    hist_by_id = {}
    with task_csv.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            hist_by_id[row["task_id"]] = row

    records = []
    for t in pop269:
        tid = t["task_id"]
        row = hist_by_id.get(tid) or {}
        valid = int(row.get("slot_validi") or 0)
        succ = int(row.get("success") or 0)
        cls = classify_margin(succ, valid)
        records.append({
            "task_id": tid,
            "app": t["app"],
            "valid_slots": valid,
            "success_count": succ,
            "stratum": cls,
        })

    by_stratum = Counter(r["stratum"] for r in records)
    print("POP_269_BY_STRATUM:", dict(by_stratum))

    # Draw 24 tasks: prioritize mixed (up to 16) + persistent_fail (up to 8); fallback to proportional if fewer
    rng = random.Random(SEED)
    mixed_pool = [r for r in records if r["stratum"] == "mixed"]
    fail_pool = [r for r in records if r["stratum"] == "persistent_fail"]
    other_pool = [r for r in records if r["stratum"].startswith("other")]

    rng.shuffle(mixed_pool)
    rng.shuffle(fail_pool)
    rng.shuffle(other_pool)

    if len(mixed_pool) + len(fail_pool) >= 24:
        n_mixed = min(16, len(mixed_pool))
        n_fail = min(24 - n_mixed, len(fail_pool))
        selected = mixed_pool[:n_mixed] + fail_pool[:n_fail]
    else:
        selected = mixed_pool + fail_pool + other_pool[: 24 - len(mixed_pool) - len(fail_pool)]

    arm_orders = [["A0-pkgfix3", "Spec-Anchor"] if i % 2 == 0 else ["Spec-Anchor", "A0-pkgfix3"] for i in range(len(selected))]
    rng.shuffle(arm_orders)

    manifest = []
    for idx, (rec, order) in enumerate(zip(selected, arm_orders), start=1):
        n_h = by_stratum[rec["stratum"]]
        a_h = sum(1 for x in selected if x["stratum"] == rec["stratum"])
        manifest.append({
            "sample_index": idx,
            **rec,
            "inclusion_prob": round(a_h / n_h, 6),
            "design_weight": round(n_h / a_h, 4),
            "arm_order": order,
        })

    (OUT_DIR / "focused_screening_sample.json").write_text(json.dumps({
        "seed": SEED,
        "population_size": len(records),
        "sample_size": len(manifest),
        "population_by_stratum": dict(by_stratum),
        "sample_by_stratum": dict(Counter(r["stratum"] for r in manifest)),
        "tasks": manifest,
    }, indent=2))
    print("FOCUSED_SAMPLE_BY_STRATUM:", dict(Counter(r["stratum"] for r in manifest)))
    print("FOCUSED_SAMPLE_BY_APP:", dict(Counter(r["app"] for r in manifest)))


if __name__ == "__main__":
    main()
