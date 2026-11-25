#!/usr/bin/env python3
"""Build eligible 297-task manifest and stratified proportional screening sample (seed=20261125)."""

from __future__ import annotations

import json
import pathlib
import random
from collections import Counter, defaultdict

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
OUT_DIR = REPO_ROOT / "benchmarks/osworld/experiments/pilot_3arms"
SNAP_TC = REPO_ROOT / "benchmarks/osworld/results/_baseline_astra_new/snapshot_finale_20261124T200719Z/documenti/TARGET_CAMPAGNA.json"
E1_PATH = REPO_ROOT / "docs/campaign_analysis/dossier_neon_20261124/campioni/insieme_conferma.json"
PILOT_PROTO = OUT_DIR / "protocol_frozen.json"
VERIFIED_JSONL = REPO_ROOT / "benchmarks/osworld/data/osworld_verified.jsonl"
BASELINE_DIR = REPO_ROOT / "benchmarks/osworld/results/_baseline_astra_new"

SEED = 20261125
SAMPLE_N = 30


def classify_rate(succ: int, valid: int) -> str:
    if valid == 0:
        return "unrated"
    r = succ / valid
    if r >= 0.80:
        return "passing"
    if r > 0.20:
        return "mixed"
    return "failing"


def main() -> None:
    tc = json.loads(SNAP_TC.read_text())
    pop361 = sorted({s[0] for s in tc["slot"]})
    e1_raw = json.loads(E1_PATH.read_text())
    e1_ids = {t["task_id"] if isinstance(t, dict) else t for t in e1_raw["task"]}
    proto = json.loads(PILOT_PROTO.read_text())
    pilot_ids = {t["task_id"] for t in proto["pilot_tasks"]}
    smoke_ids = {proto["smoke_runs"]["task_id"]}

    assert len(pop361) == 361, f"Expected 361, got {len(pop361)}"
    assert len(e1_ids) == 55
    assert len(pilot_ids) == 8
    assert len(smoke_ids) == 1
    assert not (e1_ids & pilot_ids)
    assert not (e1_ids & smoke_ids)
    assert not (pilot_ids & smoke_ids)

    eligible_ids = sorted(set(pop361) - e1_ids - pilot_ids - smoke_ids)
    assert len(eligible_ids) == 297, f"Expected 297, got {len(eligible_ids)}"

    meta = {}
    for line in VERIFIED_JSONL.read_text().splitlines():
        if line.strip():
            o = json.loads(line)
            meta[o["id"]] = o

    # Aggregate pkgfix2 historical exposure per task from bc/esiti.jsonl + estensione/esiti.jsonl (no trajectories)
    hist_slots = defaultdict(list)
    for fn in ("bc/esiti.jsonl", "estensione/esiti.jsonl"):
        p = BASELINE_DIR / fn
        if p.exists():
            for line in p.read_text().splitlines():
                if line.strip():
                    o = json.loads(line)
                    tid_o = o.get("task_id") or o.get("id")
                    if tid_o:
                        hist_slots[tid_o].append(o)

    eligible_records = []
    for tid in eligible_ids:
        app = (meta.get(tid) or {}).get("app") or (meta.get(tid) or {}).get("snapshot") or "unknown"
        slots = hist_slots.get(tid, [])
        valid_recs = [s for s in slots if s.get("verdict") in ("SUCCESS", "FAILURE")]
        valid = len(valid_recs)
        succ = sum(1 for s in valid_recs if s.get("verdict") == "SUCCESS")
        costs = [float(s["cost_usd"]) for s in valid_recs if s.get("cost_usd") is not None]
        cls = classify_rate(succ, valid)
        eligible_records.append({
            "task_id": tid,
            "app": app,
            "valid_slots": valid,
            "success_count": succ,
            "historical_class": cls,
            "mean_hist_cost_usd": round(sum(costs) / len(costs), 4) if costs else None,
        })

    (OUT_DIR / "eligible_population_297.json").write_text(json.dumps({
        "population_361": len(pop361),
        "excluded_e1": len(e1_ids),
        "excluded_pilot": len(pilot_ids),
        "excluded_smoke": len(smoke_ids),
        "eligible_count": len(eligible_records),
        "tasks": eligible_records,
    }, indent=2))

    # Print strata table
    by_cls = Counter(r["historical_class"] for r in eligible_records)
    by_app = Counter(r["app"] for r in eligible_records)
    print("ELIGIBLE_BY_CLASS:", dict(by_cls))
    print("ELIGIBLE_BY_APP:", dict(by_app))

    # Proportional allocation across historical_class (Setting A: substantially equal inclusion probability)
    # Exact proportional to 30/297:
    alloc = {}
    rem = SAMPLE_N
    items = sorted(by_cls.items())
    for k, n_h in items[:-1]:
        a = round(SAMPLE_N * n_h / len(eligible_records))
        alloc[k] = a
        rem -= a
    alloc[items[-1][0]] = rem
    print("PROPORTIONAL_ALLOCATION_30:", alloc)
    for k, a in alloc.items():
        n_h = by_cls[k]
        print(f"  stratum={k}: N_h={n_h}, n_h={a}, pi_h={a/n_h:.4f}, weight={n_h/a:.3f}")

    # Single-shot stratified random sample with secondary app-balance sorting
    rng = random.Random(SEED)
    selected = []
    for k, a in alloc.items():
        pool = [r for r in eligible_records if r["historical_class"] == k]
        rng.shuffle(pool)
        selected.extend(pool[:a])

    # Assign balanced randomized arm order (A0-pkgfix3 vs Spec-Anchor)
    arm_orders = []
    for i in range(len(selected)):
        arm_orders.append(["A0-pkgfix3", "Spec-Anchor"] if i % 2 == 0 else ["Spec-Anchor", "A0-pkgfix3"])
    rng.shuffle(arm_orders)

    sample_manifest = []
    for idx, (rec, order) in enumerate(zip(selected, arm_orders), start=1):
        n_h = by_cls[rec["historical_class"]]
        a_h = alloc[rec["historical_class"]]
        sample_manifest.append({
            "sample_index": idx,
            "block": 1 if idx <= 15 else 2,
            **rec,
            "inclusion_prob": round(a_h / n_h, 6),
            "design_weight": round(n_h / a_h, 4),
            "arm_order": order,
        })

    (OUT_DIR / "screening_sample_30.json").write_text(json.dumps({
        "seed": SEED,
        "sample_size": len(sample_manifest),
        "allocation": alloc,
        "tasks": sample_manifest,
    }, indent=2))

    # Updated cost forecast from historical costs of selected 30 tasks
    hist_costs = [r["mean_hist_cost_usd"] for r in sample_manifest if r["mean_hist_cost_usd"] is not None]
    mean_hist = sum(hist_costs) / len(hist_costs) if hist_costs else 2.05
    # 30 tasks x 2 arms = 60 runs; apply +10% conservative margin for Spec-Anchor
    est_a0 = 30 * mean_hist
    est_spec = 30 * mean_hist * 1.10
    print(f"SELECTED_HIST_COST: n_with_cost={len(hist_costs)}, mean=${mean_hist:.4f}, est_60_runs=${est_a0 + est_spec:.2f}")
    print("SELECTED_BY_CLASS:", dict(Counter(r["historical_class"] for r in sample_manifest)))
    print("SELECTED_BY_APP:", dict(Counter(r["app"] for r in sample_manifest)))


if __name__ == "__main__":
    main()
