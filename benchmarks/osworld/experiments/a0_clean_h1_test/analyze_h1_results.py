#!/usr/bin/env python3
"""Pre-registered deterministic analysis for A0-clean-H1 vs A0-pkgfix3 (19 non-E1 tasks x 2 reps).

Primary endpoint: paired tool-surface violation rate per run (task-clustered).
Secondary endpoint: paired official pass rate (SUCCESS, task-clustered).
"""

from __future__ import annotations

import datetime
import json
import math
import pathlib
import statistics
from collections import defaultdict

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
EXP_DIR = REPO_ROOT / "benchmarks/osworld/experiments/a0_clean_h1_test"
SCHEDULE_PATH = EXP_DIR / "h1_schedule_19x2.json"
MANIFEST_PATH = EXP_DIR / "h1_manifest.jsonl"
QUOTA_PATH = EXP_DIR / "h1_quota_register.jsonl"


def exact_sign_flip_p(diffs: list[float]) -> float:
    """Exact two-sided paired sign-flip permutation p-value over non-zero task-level mean diffs."""
    nz = [d for d in diffs if abs(d) > 1e-12]
    k = len(nz)
    if k == 0:
        return 1.0
    obs = abs(sum(nz))
    extreme = 0
    total = 1 << k
    for mask in range(total):
        s = 0.0
        for i in range(k):
            s += nz[i] if ((mask >> i) & 1) else -nz[i]
        if abs(s) >= obs - 1e-12:
            extreme += 1
    return round(extreme / total, 4)


def task_clustered_summary(name: str, task_diffs: list[float], a0_vals: list[int], h1_vals: list[int]) -> dict:
    n_tasks = len(task_diffs)
    n_pairs = len(a0_vals)
    mean_d = sum(task_diffs) / n_tasks if n_tasks else 0.0
    if n_tasks > 1:
        var_d = sum((d - mean_d) ** 2 for d in task_diffs) / (n_tasks - 1)
        se_d = math.sqrt(var_d / n_tasks)
    else:
        se_d = 0.0
    # t_0.975, df=18 = 2.100922
    t_crit = 2.100922 if n_tasks == 19 else 1.96
    ci_lo = mean_d - t_crit * se_d
    ci_hi = mean_d + t_crit * se_d
    pval = exact_sign_flip_p(task_diffs)
    a0_sum = sum(a0_vals)
    h1_sum = sum(h1_vals)
    rel_change = round(100.0 * (h1_sum - a0_sum) / a0_sum, 2) if a0_sum > 0 else None
    return {
        "endpoint": name,
        "n_tasks": n_tasks,
        "n_valid_pairs": n_pairs,
        "a0_count": a0_sum,
        "h1_count": h1_sum,
        "a0_rate": round(a0_sum / n_pairs, 4) if n_pairs else None,
        "h1_rate": round(h1_sum / n_pairs, 4) if n_pairs else None,
        "mean_paired_diff_h1_minus_a0": round(mean_d, 4),
        "se_task_clustered": round(se_d, 4),
        "ci95_task_clustered": [round(ci_lo, 4), round(ci_hi, 4)],
        "relative_change_pct": rel_change,
        "exact_sign_flip_p_two_sided": pval,
        "classification": ("SIGNIFICANT" if pval < 0.05 else "INCONCLUSIVE"),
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

    final_ep: dict[tuple[int, str], dict] = {}
    relaunch_eps = []
    for ep in episodes:
        key = (int(ep["pair_index"]), ep["arm"])
        if ep.get("is_relaunch"):
            relaunch_eps.append(ep)
        final_ep[key] = ep

    quota_lines = [json.loads(l) for l in QUOTA_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    q_start = quota_lines[0]["active_used_pct"]
    q_end = quota_lines[-1]["active_used_pct"]
    t_start = datetime.datetime.fromisoformat(episodes[0]["utc"]) - datetime.timedelta(seconds=float(episodes[0]["wall_s"]))
    t_end = datetime.datetime.fromisoformat(episodes[-1]["utc"])
    wall_total_h = round((t_end - t_start).total_seconds() / 3600.0, 2)
    wall_list = [float(ep["wall_s"]) for ep in episodes]

    by_task_viol: dict[str, list[float]] = defaultdict(list)
    by_task_pass: dict[str, list[float]] = defaultdict(list)
    a0_viols, h1_viols = [], []
    a0_passes, h1_passes = [], []
    a0_costs, h1_costs = [], []
    valid_pairs = 0
    cum_delta_fd = 0

    for pidx in sorted(pairs_meta):
        pm = pairs_meta[pidx]
        if (pidx, "A0-pkgfix3") not in final_ep or (pidx, "A0-clean-H1") not in final_ep:
            continue
        r_a0 = final_ep[(pidx, "A0-pkgfix3")]
        r_h1 = final_ep[(pidx, "A0-clean-H1")]
        if not (r_a0["is_valid"] and r_h1["is_valid"]):
            continue
        valid_pairs += 1
        v_a0 = 1 if r_a0["is_tool_surface_violation"] else 0
        v_h1 = 1 if r_h1["is_tool_surface_violation"] else 0
        p_a0 = 1 if r_a0["verdict"] == "SUCCESS" else 0
        p_h1 = 1 if r_h1["verdict"] == "SUCCESS" else 0

        a0_viols.append(v_a0)
        h1_viols.append(v_h1)
        a0_passes.append(p_a0)
        h1_passes.append(p_h1)
        by_task_viol[pm["task_id"]].append(float(v_h1 - v_a0))
        by_task_pass[pm["task_id"]].append(float(p_h1 - p_a0))
        if r_a0.get("api_cost_usd_ref") is not None and r_h1.get("api_cost_usd_ref") is not None:
            a0_costs.append(float(r_a0["api_cost_usd_ref"]))
            h1_costs.append(float(r_h1["api_cost_usd_ref"]))
        if pidx in pair_done_events:
            cum_delta_fd = int(pair_done_events[pidx].get("cum_delta_fd", cum_delta_fd))

    task_viol_diffs = [sum(v) / len(v) for _, v in sorted(by_task_viol.items())]
    task_pass_diffs = [sum(v) / len(v) for _, v in sorted(by_task_pass.items())]

    primary = task_clustered_summary("PRIMARY: tool-surface violation rate (H1 - A0)", task_viol_diffs, a0_viols, h1_viols)
    secondary = task_clustered_summary("SECONDARY: official pass rate SUCCESS (H1 - A0)", task_pass_diffs, a0_passes, h1_passes)

    sum_a0_c = sum(a0_costs)
    sum_h1_c = sum(h1_costs)
    overhead_pct = round(100.0 * (sum_h1_c - sum_a0_c) / sum_a0_c, 2) if sum_a0_c > 0 else None

    out = {
        "operational_compliance": {
            "pairs_completed": len(pair_done_events),
            "pairs_valid": valid_pairs,
            "total_episodes_executed": len(episodes),
            "relaunches_used": len(relaunch_eps),
            "total_429": sum(1 for e in episodes if e.get("is_429")),
            "harness_dirty_count": sum(1 for e in episodes if e.get("harness_dirty") is True),
            "arm_hash_ok_all": all(e.get("arm_hash_ok") for e in episodes),
            "image_ok_all": all(e.get("image_ok") for e in episodes),
            "gpt1_quota_start_pct": q_start,
            "gpt1_quota_end_pct": q_end,
            "gpt1_quota_consumed_pct": q_end - q_start,
            "gpt1_quota_residual_pct": 100 - q_end,
            "wall_clock_total_hours": wall_total_h,
            "wall_s_mean": round(statistics.mean(wall_list), 1),
            "wall_s_median": round(statistics.median(wall_list), 1),
            "api_eq_complete_cost_pairs": len(a0_costs),
            "api_eq_sum_A0_usd": round(sum_a0_c, 3),
            "api_eq_sum_H1_usd": round(sum_h1_c, 3),
            "api_eq_overhead_pct": overhead_pct,
            "cum_delta_fd": cum_delta_fd,
        },
        "primary_violation_rate": primary,
        "secondary_pass_rate": secondary,
    }
    (EXP_DIR / "h1_results_summary.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
