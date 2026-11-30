#!/usr/bin/env python3
"""Pre-registered deterministic analysis for A0-clean-H1 no-harm (48 fresh tasks x 1 rep)."""

from __future__ import annotations

import datetime
import json
import math
import pathlib
import statistics

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
EXP_DIR = REPO_ROOT / "benchmarks/osworld/experiments/h1_noharm_48"
SCHEDULE_PATH = EXP_DIR / "h1_noharm_schedule_48.json"
MANIFEST_PATH = EXP_DIR / "h1_noharm_manifest.jsonl"
QUOTA_PATH = EXP_DIR / "h1_noharm_quota_register.jsonl"


def exact_mcnemar_p(b: int, c: int) -> float:
    m = b + c
    if m == 0:
        return 1.0
    k = min(b, c)
    return round(min(1.0, 2.0 * sum(math.comb(m, i) * (0.5 ** m) for i in range(k + 1))), 4)


def paired_ci95(n: int, b: int, c: int) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    d = (b - c) / n
    var = ((b + c) / n - d * d) / n
    se = math.sqrt(max(var, 0.0))
    return [round(max(-1.0, d - 1.959964 * se), 4), round(min(1.0, d + 1.959964 * se), 4)]


def main() -> None:
    sched = json.loads(SCHEDULE_PATH.read_text(encoding="utf-8"))
    pairs_meta = {int(p["pair_index"]): p for p in sched["pairs"]}

    episodes = []
    pair_done = {}
    for line in MANIFEST_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        o = json.loads(line)
        if o.get("event") == "episode_done":
            episodes.append(o)
        elif o.get("event") == "pair_done":
            pair_done[int(o["pair_index"])] = o

    final_ep = {(int(e["pair_index"]), e["arm"]): e for e in episodes}
    valid_pairs = []
    for pidx in sorted(pairs_meta):
        if (pidx, "A0-pkgfix3") in final_ep and (pidx, "A0-clean-H1") in final_ep:
            a0 = final_ep[(pidx, "A0-pkgfix3")]
            h1 = final_ep[(pidx, "A0-clean-H1")]
            if a0["is_valid"] and h1["is_valid"]:
                valid_pairs.append((pairs_meta[pidx], a0, h1))

    n = len(valid_pairs)
    a0_pass = sum(1 for _, a0, _ in valid_pairs if a0["verdict"] == "SUCCESS")
    h1_pass = sum(1 for _, _, h1 in valid_pairs if h1["verdict"] == "SUCCESS")
    b_rec = sum(1 for _, a0, h1 in valid_pairs if a0["verdict"] != "SUCCESS" and h1["verdict"] == "SUCCESS")
    c_reg = sum(1 for _, a0, h1 in valid_pairs if a0["verdict"] == "SUCCESS" and h1["verdict"] != "SUCCESS")
    a0_viol = sum(1 for _, a0, _ in valid_pairs if a0["is_tool_surface_violation"])
    h1_viol = sum(1 for _, _, h1 in valid_pairs if h1["is_tool_surface_violation"])
    vb = sum(1 for _, a0, h1 in valid_pairs if a0["is_tool_surface_violation"] and not h1["is_tool_surface_violation"])
    vc = sum(1 for _, a0, h1 in valid_pairs if not a0["is_tool_surface_violation"] and h1["is_tool_surface_violation"])

    costs = [(float(a0["api_cost_usd_ref"]), float(h1["api_cost_usd_ref"])) for _, a0, h1 in valid_pairs if a0.get("api_cost_usd_ref") is not None and h1.get("api_cost_usd_ref") is not None]
    sum_a0 = sum(x for x, _ in costs)
    sum_h1 = sum(y for _, y in costs)
    wall_list = [float(e["wall_s"]) for e in episodes]

    # Per-arm operational stats (429s, relaunches, duration) & no-relaunch sensitivity
    per_arm = {}
    for arm_name in ("A0-pkgfix3", "A0-clean-H1"):
        aeps = [e for e in episodes if e.get("arm") == arm_name]
        aw = [float(e["wall_s"]) for e in aeps]
        per_arm[arm_name] = {
            "episodes": len(aeps),
            "relaunches": sum(1 for e in aeps if e.get("is_relaunch")),
            "count_429": sum(1 for e in aeps if e.get("is_429")),
            "wall_s_mean": round(statistics.mean(aw), 1) if aw else 0.0,
            "wall_s_median": round(statistics.median(aw), 1) if aw else 0.0,
        }

    relaunched_pairs = {int(e["pair_index"]) for e in episodes if e.get("is_relaunch")}
    no_rel_pairs = [(pm, a0, h1) for pm, a0, h1 in valid_pairs if int(pm["pair_index"]) not in relaunched_pairs]
    nr_n = len(no_rel_pairs)
    nr_b = sum(1 for _, a0, h1 in no_rel_pairs if a0["verdict"] != "SUCCESS" and h1["verdict"] == "SUCCESS")
    nr_c = sum(1 for _, a0, h1 in no_rel_pairs if a0["verdict"] == "SUCCESS" and h1["verdict"] != "SUCCESS")

    contam_hits = [
        {
            "pair_index": e["pair_index"],
            "task_id": e["task_id"][:8],
            "arm": e["arm"],
            "adjudication": e.get("contamination_adjudication", "FALSE_POSITIVE_PROSE_IN_TYPE_AMENDMENT_1"),
        }
        for e in episodes
        if e.get("contaminated")
    ]

    out = {
        "operational": {
            "pairs_completed": len(pair_done),
            "pairs_valid": n,
            "excluded_incomplete_pairs": [int(pidx) for pidx in sorted(pairs_meta) if pidx not in {int(pm["pair_index"]) for pm, _, _ in valid_pairs}],
            "episodes_executed": len(episodes),
            "relaunches": sum(1 for e in episodes if e.get("is_relaunch")),
            "total_429": sum(1 for e in episodes if e.get("is_429")),
            "per_arm": per_arm,
            "harness_dirty_count": sum(1 for e in episodes if e.get("harness_dirty") is True),
            "wall_s_mean": round(statistics.mean(wall_list), 1) if wall_list else 0.0,
            "active_hours": round(sum(wall_list) / 3600.0, 2),
            "api_eq_complete_cost_pairs": len(costs),
            "api_eq_sum_A0_usd": round(sum_a0, 3),
            "api_eq_sum_H1_usd": round(sum_h1, 3),
            "api_eq_overhead_pct": round(100.0 * (sum_h1 - sum_a0) / sum_a0, 2) if sum_a0 > 0 else None,
            "contamination_hits": contam_hits,
        },
        "no_harm_pass_rate": {
            "n_valid": n,
            "a0_pass": a0_pass,
            "h1_pass": h1_pass,
            "b_recoveries": b_rec,
            "c_regressions": c_reg,
            "net": b_rec - c_reg,
            "delta": round((b_rec - c_reg) / n, 4) if n else 0.0,
            "ci95_delta": paired_ci95(n, b_rec, c_reg),
            "mcnemar_p_two_sided": exact_mcnemar_p(b_rec, c_reg),
        },
        "sensitivity_no_relaunch_pairs": {
            "note": "Sensitivity on pairs with zero relaunches; carries selection-bias risk toward shorter episodes.",
            "n_valid": nr_n,
            "b_recoveries": nr_b,
            "c_regressions": nr_c,
            "net": nr_b - nr_c,
            "delta": round((nr_b - nr_c) / nr_n, 4) if nr_n else 0.0,
            "mcnemar_p_two_sided": exact_mcnemar_p(nr_b, nr_c),
        },
        "tool_surface_violations": {
            "n_valid": n,
            "a0_violations": a0_viol,
            "h1_violations": h1_viol,
            "b_prevented": vb,
            "c_induced": vc,
            "mcnemar_p_two_sided": exact_mcnemar_p(vb, vc),
        },
    }
    (EXP_DIR / "h1_noharm_results_summary.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
