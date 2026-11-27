#!/usr/bin/env python3
"""Deterministic post-run analysis for Phase 1 (34 mechanism_applicable pairs: A0-pkgfix3 vs e1card2).

Follows protocol_phase0_phase1_frozen.json:
- Primary analysis: 21 os tasks (primary independent cut n=20 excluding b6781586; fresh n=14).
- Secondary: 8 base_setup VLC (7 indep.), 34 pooled mech (30 indep., 20 fresh).
- Negative control: 5 active-tab (3 indep., expected diff = 0).
- Process measures M1-M4 from conversation.jsonl / result.json.
- Hierarchical Binomial-Logistic Bayesian posteriors: primary w1=0.0, sensitivity w1=0.5, 1.0.
- Never cites Phase 0 smoke as evidence of efficacy.
"""

from __future__ import annotations

import datetime
import json
import math
import pathlib
import statistics
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT))

from benchmarks.osworld.experiments.e1card2_mech_test.bayesian_model_verify import fit_binomial_logistic

EXP_DIR = REPO_ROOT / "benchmarks/osworld/experiments/e1card2_mech_test"
SCHEDULE_PATH = EXP_DIR / "phase1_schedule_34.json"
MANIFEST_PATH = EXP_DIR / "phase1_mech_manifest.jsonl"
QUOTA_PATH = EXP_DIR / "phase1_quota_register.jsonl"


def exact_mcnemar_p(b: int, c: int) -> float:
    m = b + c
    if m == 0:
        return 1.0
    k = min(b, c)
    return round(min(1.0, 2.0 * sum(math.comb(m, i) * (0.5 ** m) for i in range(k + 1))), 4)


def paired_diff_ci95_wald_exact(n: int, b: int, c: int) -> list[float]:
    """Paired proportion difference (b-c)/n with Bonett-Price / Wald-continuity 95% CI."""
    if n == 0:
        return [0.0, 0.0]
    d = (b - c) / n
    var = ((b + c) / n - d * d) / n
    se = math.sqrt(max(var, 0.0))
    lo = max(-1.0, d - 1.959964 * se)
    hi = min(1.0, d + 1.959964 * se)
    return [round(lo, 4), round(hi, 4)]


def summarize_cut(name: str, pair_rows: list[dict]) -> dict:
    valid = [p for p in pair_rows if p["pair_valid"]]
    n = len(valid)
    a0_pass = sum(1 for p in valid if p["a0_pass"])
    c2_pass = sum(1 for p in valid if p["c2_pass"])
    both_pass = sum(1 for p in valid if p["a0_pass"] and p["c2_pass"])
    both_fail = sum(1 for p in valid if (not p["a0_pass"]) and (not p["c2_pass"]))
    b_rec = sum(1 for p in valid if (not p["a0_pass"]) and p["c2_pass"])
    c_reg = sum(1 for p in valid if p["a0_pass"] and (not p["c2_pass"]))
    net = b_rec - c_reg
    delta = (net / n) if n else 0.0
    pval = exact_mcnemar_p(b_rec, c_reg)
    ci95 = paired_diff_ci95_wald_exact(n, b_rec, c_reg)
    verdict_cls = "SIGNIFICANT_POSITIVE" if (pval < 0.05 and net > 0) else ("SIGNIFICANT_NEGATIVE" if (pval < 0.05 and net < 0) else "INCONCLUSIVE")
    return {
        "cut": name,
        "n_planned": len(pair_rows),
        "n_valid": n,
        "a0_pass": a0_pass,
        "e1card2_pass": c2_pass,
        "a0_rate": round(a0_pass / n, 4) if n else None,
        "e1card2_rate": round(c2_pass / n, 4) if n else None,
        "both_pass": both_pass,
        "both_fail": both_fail,
        "b_recoveries": b_rec,
        "c_regressions": c_reg,
        "net": net,
        "delta": round(delta, 4),
        "ci95_delta": ci95,
        "mcnemar_p_two_sided": pval,
        "frequentist_classification": verdict_cls,
        "recoveries_task_ids": [p["task_id"][:8] for p in valid if (not p["a0_pass"]) and p["c2_pass"]],
        "regressions_task_ids": [p["task_id"][:8] for p in valid if p["a0_pass"] and (not p["c2_pass"])],
    }


def main() -> None:
    sched = json.loads(SCHEDULE_PATH.read_text(encoding="utf-8"))
    pairs_meta = {int(p["pair_index"]): p for p in sched["pairs"]}

    episodes = []
    pair_done_events = {}
    for line in MANIFEST_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        o = json.loads(line)
        if o.get("event") == "episode_done":
            episodes.append(o)
        elif o.get("event") == "pair_done":
            pair_done_events[int(o["pair_index"])] = o

    # Keep final (latest attempt) episode per (pair_index, arm)
    final_ep: dict[tuple[int, str], dict] = {}
    relaunch_eps = []
    for ep in episodes:
        key = (int(ep["pair_index"]), ep["arm"])
        if int(ep.get("attempt_num", 1)) == 2:
            relaunch_eps.append(ep)
        final_ep[key] = ep

    # Operational compliance
    quota_lines = [json.loads(l) for l in QUOTA_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    q_start = quota_lines[0]["active_used_pct"]
    q_end = quota_lines[-1]["active_used_pct"]
    t_start = datetime.datetime.fromisoformat(episodes[0]["utc"]) - datetime.timedelta(seconds=float(episodes[0]["wall_s"]))
    t_end = datetime.datetime.fromisoformat(episodes[-1]["utc"])
    wall_total_h = round((t_end - t_start).total_seconds() / 3600.0, 2)
    wall_list = [float(ep["wall_s"]) for ep in episodes]

    # Verify exact AB/BA order compliance from timestamps
    order_ok = 0
    for pidx, pm in sorted(pairs_meta.items()):
        a_first = pm["arm_order"][0]
        a_second = pm["arm_order"][1]
        ep1 = next(e for e in episodes if int(e["pair_index"]) == pidx and e["arm"] == a_first and int(e.get("attempt_num", 1)) == 1)
        ep2 = next(e for e in episodes if int(e["pair_index"]) == pidx and e["arm"] == a_second and int(e.get("attempt_num", 1)) == 1)
        if ep1["utc"] < ep2["utc"]:
            order_ok += 1

    pair_rows = []
    for pidx in sorted(pairs_meta):
        pm = pairs_meta[pidx]
        r_a0 = final_ep[(pidx, "A0-pkgfix3")]
        r_c2 = final_ep[(pidx, "e1card2")]
        p_valid = bool(r_a0["is_valid"] and r_c2["is_valid"])
        pair_rows.append({
            "pair_index": pidx,
            "task_id": pm["task_id"],
            "app": pm["app"],
            "sub_bucket": pm["sub_bucket"],
            "analysis_role": pm["analysis_role"],
            "exposure_status": pm["exposure_status"],
            "infeasible_flag": int(pm["infeasible_flag"]),
            "counts_as_independent_confirmation": bool(pm["counts_as_independent_confirmation"]),
            "order_code": pm["order_code"],
            "pair_valid": p_valid,
            "a0_pass": r_a0["verdict"] == "SUCCESS",
            "c2_pass": r_c2["verdict"] == "SUCCESS",
            "a0_verdict": r_a0["verdict"],
            "c2_verdict": r_c2["verdict"],
            "a0_answer": r_a0["answer"],
            "c2_answer": r_c2["answer"],
            "a0_val_reason": r_a0["validity_reason"],
            "c2_val_reason": r_c2["validity_reason"],
            "a0_steps": r_a0["steps_used"],
            "c2_steps": r_c2["steps_used"],
            "a0_cost": r_a0["api_cost_usd_ref"],
            "c2_cost": r_c2["api_cost_usd_ref"],
            "a0_pm": r_a0["process_measures"],
            "c2_pm": r_c2["process_measures"],
        })

    # Pre-registered cuts
    os_all = [p for p in pair_rows if p["sub_bucket"] == "os_primary"]
    os_indep = [p for p in os_all if p["counts_as_independent_confirmation"]]
    os_fresh = [p for p in os_all if p["exposure_status"] in ("baseline_only", "unexposed")]
    vlc_all = [p for p in pair_rows if p["sub_bucket"] == "vlc_base_setup_secondary"]
    vlc_indep = [p for p in vlc_all if p["counts_as_independent_confirmation"]]
    act_all = [p for p in pair_rows if p["sub_bucket"] == "active_tab_negative_control"]
    act_indep = [p for p in act_all if p["counts_as_independent_confirmation"]]
    mech_indep = [p for p in pair_rows if p["counts_as_independent_confirmation"]]
    mech_fresh = [p for p in pair_rows if p["exposure_status"] in ("baseline_only", "unexposed")]
    mech_prior_exp = [p for p in pair_rows if not p["counts_as_independent_confirmation"]]

    cuts = [
        summarize_cut("PRIMARY: os independent of e1card2 (n=20)", os_indep),
        summarize_cut("PRIMARY: os full (n=21)", os_all),
        summarize_cut("PRIMARY subgroup: os fresh/unexposed (n=14)", os_fresh),
        summarize_cut("SECONDARY: base_setup VLC full (n=8)", vlc_all),
        summarize_cut("SECONDARY: base_setup VLC independent (n=7)", vlc_indep),
        summarize_cut("NEGATIVE CONTROL: active-tab full (n=5)", act_all),
        summarize_cut("NEGATIVE CONTROL: active-tab independent (n=3)", act_indep),
        summarize_cut("SECONDARY POOLED: mechanism_applicable independent (n=30)", mech_indep),
        summarize_cut("SECONDARY POOLED: mechanism_applicable full (n=34)", pair_rows),
        summarize_cut("SECONDARY POOLED: mechanism_applicable fresh/unexposed (n=20)", mech_fresh),
        summarize_cut("EXCLUDED FROM INDEP: prior e1card2/e1b2-exposed (n=4)", mech_prior_exp),
    ]

    # Process measures M1-M4
    def pm_summary(subset: list[dict]) -> dict:
        valid = [p for p in subset if p["pair_valid"]]
        n = len(valid)
        a0_m1 = sum(1 for p in valid if p["a0_pm"]["m1_gsettings_dconf_used"])
        c2_m1 = sum(1 for p in valid if p["c2_pm"]["m1_gsettings_dconf_used"])
        a0_m2 = sum(1 for p in valid if p["a0_pm"]["m2_terminal_opened"])
        c2_m2 = sum(1 for p in valid if p["c2_pm"]["m2_terminal_opened"])
        a0_inf = [p["a0_pm"]["m3_probe_before_infeasible"] for p in valid if p["a0_pm"]["m3_probe_before_infeasible"] is not None]
        c2_inf = [p["c2_pm"]["m3_probe_before_infeasible"] for p in valid if p["c2_pm"]["m3_probe_before_infeasible"] is not None]
        return {
            "n_valid_pairs": n,
            "m1_gsettings_dconf_A0": f"{a0_m1}/{n}",
            "m1_gsettings_dconf_e1card2": f"{c2_m1}/{n}",
            "m2_terminal_A0": f"{a0_m2}/{n}",
            "m2_terminal_e1card2": f"{c2_m2}/{n}",
            "m3_probe_before_infeasible_A0": f"{sum(a0_inf)}/{len(a0_inf)}",
            "m3_probe_before_infeasible_e1card2": f"{sum(c2_inf)}/{len(c2_inf)}",
        }

    # Complete-cost API-eq comparison (comparison unit only)
    complete_cost_pairs = [p for p in pair_rows if p["pair_valid"] and p["a0_cost"] is not None and p["c2_cost"] is not None]
    sum_a0_cost = sum(float(p["a0_cost"]) for p in complete_cost_pairs)
    sum_c2_cost = sum(float(p["c2_cost"]) for p in complete_cost_pairs)
    cost_overhead_pct = round(100.0 * (sum_c2_cost - sum_a0_cost) / sum_a0_cost, 2) if sum_a0_cost > 0 else None

    # Infeasible / false-DONE summary
    inf_pairs = [p for p in pair_rows if p["infeasible_flag"] == 1]
    inf_summary = [
        {
            "task_id": p["task_id"][:8],
            "a0_verdict": p["a0_verdict"],
            "a0_answer": p["a0_answer"],
            "c2_verdict": p["c2_verdict"],
            "c2_answer": p["c2_answer"],
            "pair_delta_fd": pair_done_events[p["pair_index"]]["pair_delta_fd"],
        }
        for p in inf_pairs
    ]

    # Hierarchical Binomial-Logistic Bayesian posteriors (primary w1=0.0, sensitivity w1=0.5, 1.0)
    cut_os_indep = cuts[0]
    cut_os_all = cuts[1]
    cut_mech_indep = cuts[7]
    bayes = {
        "primary_os_indep_n20": {
            f"w1_{w1}": fit_binomial_logistic(cut_os_indep["b_recoveries"], cut_os_indep["c_regressions"], w1=w1)
            for w1 in (0.0, 0.5, 1.0)
        },
        "primary_os_full_n21": {
            f"w1_{w1}": fit_binomial_logistic(cut_os_all["b_recoveries"], cut_os_all["c_regressions"], w1=w1)
            for w1 in (0.0, 0.5, 1.0)
        },
        "pooled_mech_indep_n30": {
            f"w1_{w1}": fit_binomial_logistic(cut_mech_indep["b_recoveries"], cut_mech_indep["c_regressions"], w1=w1)
            for w1 in (0.0, 0.5, 1.0)
        },
    }

    # Tool-surface violation counts in Phase 1
    tsv_a0 = sum(1 for p in pair_rows if p["a0_val_reason"] == "tool_surface_violation_official_failure")
    tsv_c2 = sum(1 for p in pair_rows if p["c2_val_reason"] == "tool_surface_violation_official_failure")

    out = {
        "operational_compliance": {
            "pairs_completed": len(pair_done_events),
            "pairs_valid": sum(1 for p in pair_rows if p["pair_valid"]),
            "total_episodes_executed": len(episodes),
            "relaunches_used": len(relaunch_eps),
            "relaunch_details": [
                {"pair_index": e["pair_index"], "task_id": e["task_id"][:8], "arm": e["arm"], "final_valid": e["is_valid"], "final_reason": e["validity_reason"]}
                for e in relaunch_eps
            ],
            "total_429": sum(1 for e in episodes if e.get("is_429")),
            "harness_dirty_count": sum(1 for e in episodes if e.get("harness_dirty") is True),
            "arm_hash_ok_all": all(e.get("arm_hash_ok") for e in episodes),
            "image_ok_all": all(e.get("image_ok") for e in episodes),
            "ab_ba_order_compliant_pairs": f"{order_ok}/34",
            "gpt1_quota_start_pct": q_start,
            "gpt1_quota_end_pct": q_end,
            "gpt1_quota_consumed_pct": q_end - q_start,
            "gpt1_quota_residual_pct": 100 - q_end,
            "wall_clock_total_hours": wall_total_h,
            "wall_s_mean": round(statistics.mean(wall_list), 1),
            "wall_s_median": round(statistics.median(wall_list), 1),
            "wall_s_max": round(max(wall_list), 1),
            "api_eq_complete_cost_pairs": len(complete_cost_pairs),
            "api_eq_sum_A0_usd": round(sum_a0_cost, 3),
            "api_eq_sum_e1card2_usd": round(sum_c2_cost, 3),
            "api_eq_overhead_pct": cost_overhead_pct,
            "tool_surface_violations_A0": tsv_a0,
            "tool_surface_violations_e1card2": tsv_c2,
        },
        "infeasible_false_done": {
            "cum_delta_fd": sum(x["pair_delta_fd"] for x in inf_summary),
            "tasks": inf_summary,
        },
        "outcome_cuts": cuts,
        "process_measures": {
            "os_primary_n21": pm_summary(os_all),
            "os_primary_indep_n20": pm_summary(os_indep),
            "vlc_secondary_n8": pm_summary(vlc_all),
            "active_tab_neg_control_n5": pm_summary(act_all),
            "all_mech_n34": pm_summary(pair_rows),
        },
        "hierarchical_binomial_logistic_posteriors": bayes,
    }
    (EXP_DIR / "phase1_results_summary.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
