#!/usr/bin/env python3
"""Build frozen pre-registration, 19x2 balanced crossover schedule, and power analysis for A0-clean-H1.

Strictly offline: reads only exposure_summary.json, exposure_registry_361.csv,
phase1_results_summary.json, and arms.py. Never opens E1 trajectories or runs LLMs/sandboxes.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import pathlib
import random
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT))

from benchmarks.osworld.arms import A0_CLEAN_H1_CARD

CONS_DIR = REPO_ROOT / "benchmarks/osworld/experiments/consolidation_20261126"
PHASE1_DIR = REPO_ROOT / "benchmarks/osworld/experiments/e1card2_mech_test"
OUT_DIR = REPO_ROOT / "benchmarks/osworld/experiments/a0_clean_h1_test"

EXPECTED_IMAGE = (
    "ghcr.io/longobucco/osworld-ab@sha256:"
    "5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e"
)


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def clustered_paired_power(n_tasks: int, reps: int, p10: float, p01: float, rho: float, alpha: float = 0.05) -> dict:
    """Two-sided normal-approx paired power with R reps/task and intra-task correlation rho."""
    delta = p10 - p01
    var_single = p10 + p01 - delta * delta
    deff = 1.0 + (reps - 1) * rho
    n_eff = (n_tasks * reps) / deff
    se = math.sqrt((var_single / (n_tasks * reps)) * deff)
    z_crit = 1.959963984540054
    ncp = abs(delta) / se if se > 0 else 0.0
    pw = (1.0 - _norm_cdf(z_crit - ncp)) + _norm_cdf(-z_crit - ncp) if se > 0 else 0.0
    return {
        "n_tasks": n_tasks,
        "reps": reps,
        "rho": rho,
        "design_effect": round(deff, 3),
        "n_eff": round(n_eff, 2),
        "p10": p10,
        "p01": p01,
        "delta": round(delta, 4),
        "power_two_sided": round(pw, 4),
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    cons_summary = json.loads((CONS_DIR / "exposure_summary.json").read_text(encoding="utf-8"))
    phase1_summary = json.loads((PHASE1_DIR / "phase1_results_summary.json").read_text(encoding="utf-8"))

    reg_map = {}
    with (CONS_DIR / "exposure_registry_361.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            reg_map[r["task_id"]] = r

    # Exact 19 non-E1 historical tool-surface violation tasks (0 E1 overlap)
    h1_info = cons_summary["a0_clean_h1_23_violation_tasks"]
    e1_set = set(h1_info["E1_task_ids"])
    non_e1_19 = sorted(t for t in h1_info["task_ids"] if t not in e1_set)
    assert len(non_e1_19) == 19
    assert all(reg_map[t]["in_E1_55"] == "0" for t in non_e1_19)

    rng = random.Random(20261127)
    shuffled = list(non_e1_19)
    rng.shuffle(shuffled)
    global_flip = rng.choice([0, 1])

    # 2 repetitions per task with exact AB/BA crossover balance:
    # Rep 1: pairs 1..19 (10 AB / 9 BA or 9 AB / 10 BA)
    # Rep 2: pairs 20..38 (exact reverse order for each task -> 19 AB / 19 BA total)
    pairs = []
    pair_idx = 0
    for rep in (1, 2):
        for i, tid in enumerate(shuffled):
            pair_idx += 1
            is_ab = ((i + global_flip) % 2 == 0) if rep == 1 else ((i + global_flip) % 2 == 1)
            order = ["A0-pkgfix3", "A0-clean-H1"] if is_ab else ["A0-clean-H1", "A0-pkgfix3"]
            r = reg_map[tid]
            pairs.append({
                "pair_index": pair_idx,
                "block_id": ((pair_idx - 1) // 6) + 1,
                "rep": rep,
                "task_id": tid,
                "app": r["app"],
                "mechanism_stratum": r["mechanism_stratum"],
                "exposure_status": r["exposure_status"],
                "infeasible_flag": int(r["infeasible_flag"]),
                "arm_order": order,
                "order_code": "AB" if is_ab else "BA",
            })

    assert len(pairs) == 38
    assert sum(1 for p in pairs if p["order_code"] == "AB") == 19
    assert sum(1 for p in pairs if p["order_code"] == "BA") == 19

    schedule_obj = {
        "schema_version": "1.0",
        "seed": 20261127,
        "n_tasks": 19,
        "reps_per_task": 2,
        "total_pairs": 38,
        "total_base_runs": 76,
        "max_relaunches": 6,
        "block_size_pairs": 6,
        "checkpoint_after_pair": 19,
        "balance_counts": {"AB": 19, "BA": 19},
        "pairs": pairs,
    }
    (OUT_DIR / "h1_schedule_19x2.json").write_text(json.dumps(schedule_obj, indent=2) + "\n", encoding="utf-8")

    # Quota and duration estimates directly from Phase 1 empirical data
    p1_op = phase1_summary["operational_compliance"]
    p1_pct_per_run = p1_op["gpt1_quota_consumed_pct"] / p1_op["total_episodes_executed"]  # 8 / 69 = 0.11594
    p1_min_per_run = p1_op["wall_s_mean"] / 60.0  # 5.043 min/run
    rho_non_e1 = cons_summary["empirical_baseline_icc_rho"]["non_E1_306"]["rho_icc"]  # 0.8158

    # Power calculations for Primary (violation reduction) and Secondary (pass rate)
    # Historical violation rate on these 19 tasks in pkgfix2 is ~38% (44/115 slots across 23 tasks).
    # Primary endpoint: paired violation reduction (p10 = A0 violates & H1 complies, p01 = A0 complies & H1 violates)
    power_primary_violation = (
        [clustered_paired_power(19, 2, 0.35, 0.02, rho) for rho in (0.0, 0.3, 0.5, rho_non_e1)]
        + [clustered_paired_power(19, 2, 0.25, 0.02, rho) for rho in (0.0, 0.3, 0.5, rho_non_e1)]
    )
    # Secondary endpoint: paired pass-rate gain (if ~56.3% of prevented violations pass -> +14 to +20 pp)
    power_secondary_pass = (
        [clustered_paired_power(19, 2, 0.20, 0.02, rho) for rho in (0.0, 0.5, rho_non_e1)]
        + [clustered_paired_power(19, 2, 0.14, 0.02, rho) for rho in (0.0, 0.5, rho_non_e1)]
    )

    h1_sha256 = hashlib.sha256(A0_CLEAN_H1_CARD.encode("utf-8")).hexdigest()
    arms_py_sha256 = hashlib.sha256((REPO_ROOT / "benchmarks/osworld/arms.py").read_bytes()).hexdigest()

    protocol = {
        "protocol_id": "a0_clean_h1_19x2_v1",
        "frozen_utc": "2026-11-27T07:25:00+00:00",
        "status": "PRE-REGISTERED_OFFLINE_PENDING_APPROVAL",
        "arm_definition": {
            "control": {"name": "A0-pkgfix3", "OSW_ASTRA_ARM": "", "arm_addendum_sha256": None},
            "treatment": {
                "name": "A0-clean-H1",
                "OSW_ASTRA_ARM": "a0_clean_h1",
                "integration_point": "benchmarks/osworld/arms.py -> ADDENDA['a0_clean_h1']",
                "text": A0_CLEAN_H1_CARD,
                "arm_addendum_sha256": h1_sha256,
                "arms_py_sha256": arms_py_sha256,
                "new_tools_added": [],
                "evaluator_or_gold_info_used": False,
            },
            "guest_image": EXPECTED_IMAGE,
            "suffix": "pkgfix3d",
            "step_budget": 100,
        },
        "design": {
            "n_tasks": 19,
            "e1_overlap": 0,
            "reps_per_task": 2,
            "total_pairs": 38,
            "total_base_runs": 76,
            "max_relaunches": 6,
            "relaunch_policy": "Pre-defined infrastructure invalidity only, never outcome-based.",
            "crossover_balance": "Exact AB/BA crossover: every task runs once AB (Rep 1) and once BA (Rep 2) or vice versa.",
            "checkpoint_after_pair": 19,
        },
        "endpoints": {
            "primary": {
                "name": "Paired tool-surface violation rate per run",
                "definition": "Proportion of valid runs scoring tool_surface_violation_official_failure (A0-clean-H1 minus A0-pkgfix3), clustered by task (n=19, 2 reps).",
                "success_criterion": "Relative reduction >= 70% in tool-surface violations vs. paired A0-pkgfix3.",
            },
            "secondary": {
                "name": "Paired official pass rate (SUCCESS)",
                "definition": "Task-clustered paired pass-rate difference (A0-clean-H1 minus A0-pkgfix3) across the 19x2 pairs.",
                "non_significant_interpretation": "INCONCLUSIVE (not negative) if p >= 0.05.",
            },
        },
        "power_analysis": {
            "empirical_baseline_icc_rho_non_e1": rho_non_e1,
            "primary_violation_reduction": power_primary_violation,
            "secondary_pass_rate": power_secondary_pass,
        },
        "operational_rules": {
            "account": "gpt1 (prolite weekly subscription quota only; no API, no other accounts)",
            "quota_stop_rule": "Hard pre-block stop if active_used_pct > 77.0% (min 20% residual weekly quota; 3.0% reserve per 6-pair block). week_used=None NEVER treated as unlimited.",
            "false_done_rule": "Same calibrated paired Delta_FD rule as Phase 1 (pause at +1, immediate stop at >= +2).",
            "burst_429_rule": "Stop on 2 consecutive 429s or >= 3 total.",
            "sandbox_cleanup": "Verify ABSENT_DELETED after every run.",
            "deadline_experimental_results": "2026-12-11",
        },
        "phase1_based_forecasts": {
            "phase1_empirical_pct_per_run": round(p1_pct_per_run, 4),
            "phase1_empirical_min_per_run": round(p1_min_per_run, 2),
            "h1_76_runs_expected_quota_pct": round(76 * p1_pct_per_run, 2),
            "h1_82_max_runs_expected_quota_pct": round(82 * p1_pct_per_run, 2),
            "h1_76_runs_conservative_upper_quota_pct": round(76 * 0.175, 2),
            "h1_76_runs_expected_hours_serial": round((76 * p1_min_per_run) / 60.0, 2),
            "h1_82_max_runs_expected_hours_serial": round((82 * p1_min_per_run) / 60.0, 2),
            "current_gpt1_used_pct": p1_op["gpt1_quota_end_pct"],
            "projected_post_h1_used_pct_if_before_nov30": round(p1_op["gpt1_quota_end_pct"] + 76 * p1_pct_per_run, 1),
            "next_weekly_reset_utc": "2026-11-30T14:52:18+00:00",
        },
    }
    (OUT_DIR / "protocol_h1_frozen.json").write_text(json.dumps(protocol, indent=2) + "\n", encoding="utf-8")
    print("WROTE protocol_h1_frozen.json and h1_schedule_19x2.json")
    print("FORECASTS:", json.dumps(protocol["phase1_based_forecasts"], indent=2))
    print("POWER_PRIMARY:", json.dumps(power_primary_violation, indent=2))
    print("POWER_SECONDARY:", json.dumps(power_secondary_pass, indent=2))


if __name__ == "__main__":
    main()
