#!/usr/bin/env python3
"""Reproducible aggregation of all experimental phases from frozen manifests.

Reads only archived/frozen JSONL manifests and sample/protocol JSON files
(no raw trajectories, no E1 confirmation tasks) and writes a structured
JSON summary for the final English closure report.
"""

from __future__ import annotations

import json
import math
import pathlib
from collections import defaultdict

EXP_DIR = pathlib.Path(__file__).resolve().parent
DOCS_DIR = EXP_DIR / "docs"

# Student-t critical value (two-sided alpha=0.05, df=9 for persistent_fail n=10)
T_CRIT_DF9_95 = 2.262157


def load_episodes(manifest_path: pathlib.Path) -> list[dict]:
    """Load all 'episode_done' records from a JSONL manifest."""
    out = []
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        obj = json.loads(line)
        if obj.get("event") == "episode_done":
            out.append(obj)
    return out


def exact_mcnemar_p(recoveries: int, regressions: int) -> float:
    """Two-sided exact McNemar p-value on discordant pairs."""
    n_disc = recoveries + regressions
    if n_disc == 0:
        return 1.0
    k = min(recoveries, regressions)
    p = 2.0 * sum(math.comb(n_disc, i) * (0.5 ** n_disc) for i in range(0, k + 1))
    return min(1.0, p)


def clopper_pearson_ci(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Exact two-sided Clopper-Pearson binomial confidence interval via bisection."""
    if n == 0:
        return (0.0, 1.0)

    def binom_cdf_upper(p: float, k_val: int) -> float:
        return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(k_val, n + 1))

    def binom_cdf_lower(p: float, k_val: int) -> float:
        return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(0, k_val + 1))

    if k == 0:
        lo = 0.0
    else:
        a, b = 0.0, 1.0
        for _ in range(80):
            m = 0.5 * (a + b)
            if binom_cdf_upper(m, k) > alpha / 2.0:
                b = m
            else:
                a = m
        lo = 0.5 * (a + b)

    if k == n:
        hi = 1.0
    else:
        a, b = 0.0, 1.0
        for _ in range(80):
            m = 0.5 * (a + b)
            if binom_cdf_lower(m, k) > alpha / 2.0:
                a = m
            else:
                b = m
        hi = 0.5 * (a + b)

    return (round(lo, 4), round(hi, 4))


def summarize_pilot() -> dict:
    """Aggregate the 48-run 3-arm pilot (Tranche 1 + Tranche 2)."""
    t1 = load_episodes(EXP_DIR / "archive/tranche1_live_manifest.jsonl")
    t2 = load_episodes(EXP_DIR / "archive/tranche2_live_manifest.jsonl")
    for e in t1:
        e["rep"] = 1
    for e in t2:
        e["rep"] = 2
    eps = t1 + t2

    def is_valid(e: dict) -> bool:
        return (
            e.get("evidence_class") == "AGENT_EVIDENCE"
            and not e.get("contaminated")
            and e.get("verdict") in ("SUCCESS", "FAILURE")
        )

    by_pair = defaultdict(dict)
    sentinels = defaultdict(lambda: defaultdict(int))
    for e in eps:
        if e.get("group") == "target":
            by_pair[(e["task_id"], e["rep"])][e["arm"]] = e
        elif e.get("group") == "sentinel":
            if e.get("verdict") == "SUCCESS":
                sentinels[e["arm"]]["success"] += 1
            sentinels[e["arm"]]["total"] += 1

    paired = {}
    for cand in ("Spec-Anchor", "RO-ACI"):
        c = defaultdict(int)
        for (_, _), arms in by_pair.items():
            a0, ca = arms["A0-pkgfix3"], arms[cand]
            if not (is_valid(a0) and is_valid(ca)):
                c["uncomparable"] += 1
            elif a0["verdict"] == "FAILURE" and ca["verdict"] == "SUCCESS":
                c["recovery"] += 1
            elif a0["verdict"] == "SUCCESS" and ca["verdict"] == "FAILURE":
                c["regression"] += 1
            elif a0["verdict"] == "SUCCESS" and ca["verdict"] == "SUCCESS":
                c["both_pass"] += 1
            else:
                c["both_fail"] += 1
        paired[cand] = dict(c)

    costs_all = {
        arm: round(sum(float(e.get("api_cost_usd") or 0.0) for e in eps if e["arm"] == arm), 6)
        for arm in ("A0-pkgfix3", "Spec-Anchor", "RO-ACI")
    }
    return {
        "attempts": len(eps),
        "valid_episodes": sum(is_valid(e) for e in eps),
        "invalid_episodes": sum(not is_valid(e) for e in eps),
        "paired_target": paired,
        "sentinels": {k: dict(v) for k, v in sentinels.items()},
        "total_api_cost_usd": round(sum(costs_all.values()), 6),
        "api_cost_by_arm_usd": costs_all,
        "total_daytona_est_usd": round(sum(float(e.get("daytona_est_usd") or 0.0) for e in eps), 6),
    }


def summarize_general_screening() -> dict:
    """Aggregate the general screening (Block 1 + Block 2, 56 executed attempts)."""
    b1 = load_episodes(EXP_DIR / "screening_block1_manifest.jsonl")
    b2 = load_episodes(EXP_DIR / "screening_block2_manifest.jsonl")
    eps = b1 + b2

    def is_valid(e: dict) -> bool:
        return e.get("evidence_class") == "AGENT_EVIDENCE" and e.get("verdict") in ("SUCCESS", "FAILURE")

    by_task = defaultdict(dict)
    for e in eps:
        by_task[e["sample_index"]][e["arm"]] = e

    c = defaultdict(int)
    opp_reg = 0
    ca0 = csp = 0.0
    block2_uncomparable = []
    for idx in sorted(by_task):
        arms = by_task[idx]
        a0, sp = arms["A0-pkgfix3"], arms["Spec-Anchor"]
        if is_valid(a0) and is_valid(sp):
            if a0["verdict"] == "SUCCESS":
                opp_reg += 1
            ca0 += float(a0.get("api_cost_usd") or 0.0)
            csp += float(sp.get("api_cost_usd") or 0.0)
            if a0["verdict"] == "FAILURE" and sp["verdict"] == "SUCCESS":
                c["recovery"] += 1
            elif a0["verdict"] == "SUCCESS" and sp["verdict"] == "FAILURE":
                c["regression"] += 1
            elif a0["verdict"] == "SUCCESS" and sp["verdict"] == "SUCCESS":
                c["both_pass"] += 1
            else:
                c["both_fail"] += 1
        else:
            c["uncomparable"] += 1
            if idx >= 16:
                block2_uncomparable.append({
                    "sample_index": idx,
                    "task_id": a0["task_id"],
                    "app": a0["app"],
                    "a0_evidence_class": a0.get("evidence_class"),
                    "spec_evidence_class": sp.get("evidence_class"),
                    "cause": "tool_surface_violation_with_unpopulated_infra_validity",
                })

    n_valid = c["recovery"] + c["regression"] + c["both_pass"] + c["both_fail"]
    disc_ci = clopper_pearson_ci(0, n_valid)
    return {
        "planned_attempts": 60,
        "executed_attempts": len(eps),
        "unlaunched_attempts": 60 - len(eps),
        "valid_episodes": sum(is_valid(e) for e in eps),
        "invalid_episodes": sum(not is_valid(e) for e in eps),
        "paired": dict(c),
        "valid_pairs": n_valid,
        "regression_opportunities": opp_reg,
        "zero_discordance_exact_95ci_rate": list(disc_ci),
        "historical_composition_pkgfix2": {
            "sampled_30": {"passing": 19, "failing": 10, "unrated": 1},
            "valid_21": {"passing": 16, "failing": 5},
        },
        "block2_uncomparable_tasks": block2_uncomparable,
        "sensitivity_if_4_tool_surface_violations_counted_as_valid_failure": {
            "valid_pairs_block2": 13,
            "valid_pairs_total": 24,
            "recoveries": 0,
            "regressions": 0,
            "both_pass": 17,
            "both_fail": 7,
            "rule_outcome_if_applied": "STOP (under screening_block1_addendum.json precedence rule 2: valid_pairs >= 24 and net_count <= 0)",
            "formal_decision_unchanged": "INCONCLUSIVE",
        },
        "comparable_api_cost_a0_usd": round(ca0, 6),
        "comparable_api_cost_spec_usd": round(csp, 6),
        "comparable_overhead_pct": round((csp / ca0 - 1.0) * 100.0, 2) if ca0 else None,
        "total_api_cost_usd": round(sum(float(e.get("api_cost_usd") or 0.0) for e in eps), 6),
        "total_daytona_est_usd": round(sum(float(e.get("daytona_est_usd") or 0.0) for e in eps), 6),
        "decision": "INCONCLUSIVE_INSUFFICIENT_COVERAGE",
    }


def summarize_focused_screening() -> dict:
    """Aggregate the 24-task focused screening with stratified 79-task reweighted estimate."""
    eps = load_episodes(EXP_DIR / "focused_screening_manifest.jsonl")
    sample = json.loads((EXP_DIR / "focused_screening_sample.json").read_text(encoding="utf-8"))

    by_task = defaultdict(dict)
    for e in eps:
        by_task[e["sample_index"]][e["arm"]] = e

    c = defaultdict(int)
    stratum_diffs: dict[str, list[int]] = defaultdict(list)
    opp_rec = opp_reg = 0
    ca0_23 = csp_23 = 0.0
    ca0_22 = csp_22 = 0.0
    ca0_24_raw = csp_24_raw = 0.0
    missing_cost_tasks = []
    discordant = []

    for idx in sorted(by_task):
        a0, sp = by_task[idx]["A0-pkgfix3"], by_task[idx]["Spec-Anchor"]
        st = a0["stratum"]
        if a0["is_valid"] and sp["is_valid"]:
            if a0["verdict"] == "FAILURE":
                opp_rec += 1
            if a0["verdict"] == "SUCCESS":
                opp_reg += 1
            if a0["verdict"] == "FAILURE" and sp["verdict"] == "SUCCESS":
                c["recovery"] += 1
                stratum_diffs[st].append(1)
                discordant.append({"sample_index": idx, "task_id": a0["task_id"], "app": a0["app"], "stratum": st, "type": "recovery", "trajectory_read": False, "classification": "undetermined"})
            elif a0["verdict"] == "SUCCESS" and sp["verdict"] == "FAILURE":
                c["regression"] += 1
                stratum_diffs[st].append(-1)
                note = "tool_surface_violation_in_spec_anchor" if a0["task_id"].startswith("82bc8d6a") else ("false_DONE_on_infeasible_in_spec_anchor" if a0["task_id"].startswith("4783cc41") else None)
                discordant.append({"sample_index": idx, "task_id": a0["task_id"], "app": a0["app"], "stratum": st, "type": "regression", "trajectory_read": False, "classification": "undetermined", "note": note})
            elif a0["verdict"] == "SUCCESS" and sp["verdict"] == "SUCCESS":
                c["both_pass"] += 1
                stratum_diffs[st].append(0)
            else:
                c["both_fail"] += 1
                stratum_diffs[st].append(0)

            c0_raw, cs_raw = a0.get("api_cost_usd"), sp.get("api_cost_usd")
            ca0_24_raw += float(c0_raw or 0.0)
            csp_24_raw += float(cs_raw or 0.0)
            if c0_raw is None or cs_raw is None:
                missing_cost_tasks.append({"sample_index": idx, "task_id": a0["task_id"], "a0_cost": c0_raw, "spec_cost": cs_raw})
            else:
                ca0_23 += float(c0_raw)
                csp_23 += float(cs_raw)
                if not a0["task_id"].startswith("bb83cab4"):
                    ca0_22 += float(c0_raw)
                    csp_22 += float(cs_raw)
        else:
            c["uncomparable"] += 1

    # Stratified finite-population estimate over N=79 margin tasks
    pop_strata = {"mixed": sample["population_by_stratum"]["mixed"], "persistent_fail": sample["population_by_stratum"]["persistent_fail"]}
    n_pop = sum(pop_strata.values())
    stratum_stats = {}
    weighted_sum = 0.0
    var_weighted_sum = 0.0
    for st, n_h in pop_strata.items():
        vals = stratum_diffs[st]
        m_h = len(vals)
        mean_h = sum(vals) / m_h
        s2_h = sum((x - mean_h) ** 2 for x in vals) / (m_h - 1) if m_h > 1 else 0.0
        fpc = 1.0 - (m_h / n_h)
        se_h = math.sqrt(fpc * s2_h / m_h)
        ci_h = [round(mean_h - T_CRIT_DF9_95 * se_h, 4), round(mean_h + T_CRIT_DF9_95 * se_h, 4)] if fpc > 0 else [round(mean_h, 4), round(mean_h, 4)]
        stratum_stats[st] = {
            "N_h": n_h,
            "n_h": m_h,
            "weight": round(n_h / m_h, 4),
            "fpc": round(fpc, 4),
            "recoveries": sum(1 for x in vals if x == 1),
            "regressions": sum(1 for x in vals if x == -1),
            "net_count": sum(vals),
            "mean_diff": round(mean_h, 4),
            "se_fpc": round(se_h, 4),
            "ci95_t": ci_h,
        }
        weighted_sum += n_h * mean_h
        var_weighted_sum += (n_h ** 2) * (fpc * s2_h / m_h)

    pop_mean = weighted_sum / n_pop
    pop_se = math.sqrt(var_weighted_sum) / n_pop
    pop_ci = [round(pop_mean - T_CRIT_DF9_95 * pop_se, 4), round(pop_mean + T_CRIT_DF9_95 * pop_se, 4)]

    # Exact Clopper-Pearson 95% CIs for persistent_fail recovery & regression rates (n=10)
    pf_rec = stratum_stats["persistent_fail"]["recoveries"]
    pf_reg = stratum_stats["persistent_fail"]["regressions"]
    pf_n = stratum_stats["persistent_fail"]["n_h"]
    pf_rec_ci = clopper_pearson_ci(pf_rec, pf_n)
    pf_reg_ci = clopper_pearson_ci(pf_reg, pf_n)
    pf_net_cp_approx = [round(pf_rec_ci[0] - pf_reg_ci[1], 4), round(pf_rec_ci[1] - pf_reg_ci[0], 4)]
    mx_net = stratum_stats["mixed"]["net_count"]
    pop_cp_recombined_approx = [
        round((mx_net + pop_strata["persistent_fail"] * pf_net_cp_approx[0]) / n_pop, 4),
        round((mx_net + pop_strata["persistent_fail"] * pf_net_cp_approx[1]) / n_pop, 4),
    ]
    stratum_stats["mixed"]["single_run_note"] = "Census of all 14 mixed tasks, but 1 run per task; SE_fpc=0 does not capture run-to-run stochastic variance."
    stratum_stats["persistent_fail"]["clopper_pearson_95ci_recovery_rate"] = list(pf_rec_ci)
    stratum_stats["persistent_fail"]["clopper_pearson_95ci_regression_rate"] = list(pf_reg_ci)
    stratum_stats["persistent_fail"]["clopper_pearson_recombined_net_ci_approx"] = pf_net_cp_approx

    b, r = c["recovery"], c["regression"]
    ci_lo, ci_hi = clopper_pearson_ci(b, b + r)
    return {
        "primary_metric_in_frozen_protocol": "Unweighted paired net count on 24 valid pairs (recoveries - regressions); formal decision STOP unchanged.",
        "population_reconciliation": {
            "eligible_297": 297,
            "excluded_executed_general_screening": 28,
            "returned_unlaunched_general_screening": 2,
            "post_general_population_269": sample["population_size"],
            "population_by_stratum": sample["population_by_stratum"],
            "margin_subpopulation_79": n_pop,
            "sample_by_stratum": sample["sample_by_stratum"],
        },
        "attempts": len(eps),
        "valid_episodes": sum(1 for e in eps if e["is_valid"]),
        "valid_pairs": c["recovery"] + c["regression"] + c["both_pass"] + c["both_fail"],
        "paired": dict(c),
        "net_count": b - r,
        "recovery_opportunities": opp_rec,
        "regression_opportunities": opp_reg,
        "mcnemar_exact_p": round(exact_mcnemar_p(b, r), 4),
        "clopper_pearson_95ci_recovery_share": [ci_lo, ci_hi],
        "stratified_79_task_estimate": {
            "by_stratum": stratum_stats,
            "reweighted_mean_diff": round(pop_mean, 4),
            "reweighted_se_fpc": round(pop_se, 4),
            "reweighted_ci95_t_df9": pop_ci,
            "reweighted_ci95_cp_recombined_approx": pop_cp_recombined_approx,
            "cp_approximation_note": "Conservative approximation obtained by recombining exact 95% Clopper-Pearson bounds on persistent_fail recovery rate (2/10) and regression rate (0/10) with the observed mixed stratum census (-3/14).",
            "low_power_risk_note": "persistent_fail has n=10 sampled from N=65 (weight 6.5 per task), yielding wide uncertainty and low statistical power.",
        },
        "discordant_pairs": discordant,
        "cost_unadjusted_24_pairs_with_missing_zero": {
            "a0_usd": round(ca0_24_raw, 6),
            "spec_usd": round(csp_24_raw, 6),
            "overhead_pct": round((csp_24_raw / ca0_24_raw - 1.0) * 100.0, 2),
            "note": "Unadjusted figure treating missing A0 cost on 36037439 as 0; superseded by 23 complete-cost pairs.",
        },
        "cost_complete_pairs_23": {
            "excluded_missing_cost": missing_cost_tasks,
            "a0_usd": round(ca0_23, 6),
            "spec_usd": round(csp_23, 6),
            "overhead_pct": round((csp_23 / ca0_23 - 1.0) * 100.0, 2),
        },
        "cost_posthoc_without_bb83cab4_22": {
            "a0_usd": round(ca0_22, 6),
            "spec_usd": round(csp_22, 6),
            "overhead_pct": round((csp_22 / ca0_22 - 1.0) * 100.0, 2),
            "post_hoc_note": "Post-hoc sensitivity excluding single outlier bb83cab4 (+$5.64).",
        },
        "total_api_cost_recorded_usd": round(sum(float(e.get("api_cost_usd") or 0.0) for e in eps), 6),
        "total_daytona_est_usd": round(sum(float(e.get("daytona_est_usd") or 0.0) for e in eps), 6),
        "decision": "STOP",
    }


def main() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    summary = {
        "pilot_48": summarize_pilot(),
        "general_screening_56": summarize_general_screening(),
        "focused_screening_48": summarize_focused_screening(),
    }
    out_path = DOCS_DIR / "summary_metrics.json"
    out_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
