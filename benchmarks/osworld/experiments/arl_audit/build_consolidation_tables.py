#!/usr/bin/env python3
"""Build the 361-task exposure registry, mechanism/no-harm strata, and power/cost summaries.

Writes directly to the tracked directory:
  benchmarks/osworld/experiments/consolidation_20261126/

Reads only frozen metadata, manifests, phase3_sets.json, tentativi.csv, and non-E1
historical cost summaries. Never opens raw trajectories or result.json files of the
55 E1 confirmation tasks.
"""

from __future__ import annotations

import csv
import json
import math
import pathlib
import random
from collections import Counter, defaultdict

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
OUT_DIR = REPO_ROOT / "benchmarks/osworld/experiments/consolidation_20261126"
DOSSIER_DIR = REPO_ROOT / "docs/campaign_analysis/dossier_neon_20261124"
PILOT_DIR = REPO_ROOT / "benchmarks/osworld/experiments/pilot_3arms"
ARL_DIR = REPO_ROOT / "benchmarks/osworld/experiments/arl_audit"

# Phase 3 set -> documented experiments & arms (verified from campaign_analysis/EXPERIMENTS.md)
# Note: X22 (heldoutC, heldoutCsat) was pre-registered but never executed.
PHASE3_SET_EXPOSURE: dict[str, dict] = {
    "controls": {
        "experiments_arms": "X4 (A0), X5 (e1card), X10 (e1card2), X12 (code=e1card2+run_command)",
        "exposed_to_e1card2_text": True,
    },
    "heldoutP": {
        "experiments_arms": "X16 (A0, e1b2=e1card2+evaluator_para); flagged broken checker in F1",
        "exposed_to_e1card2_text": True,
    },
    "heldoutC": {
        "experiments_arms": "X22 pre-registered set (never executed; A0 baseline/replication only)",
        "exposed_to_e1card2_text": False,
    },
    "heldoutCsat": {
        "experiments_arms": "X22 pre-registered set (never executed; A0 baseline/replication only)",
        "exposed_to_e1card2_text": False,
    },
    "heldoutH": {
        "experiments_arms": "X8 pre-registered set (never executed; A0 baseline only)",
        "exposed_to_e1card2_text": False,
    },
    "heldoutPsat": {
        "experiments_arms": "X16 pre-registered set (0/21 executed; A0 baseline only)",
        "exposed_to_e1card2_text": False,
    },
}


def load_manifest_task_arms(path: pathlib.Path, label: str) -> dict[str, set[str]]:
    hits: dict[str, set[str]] = defaultdict(set)
    if not path.exists():
        return hits
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        o = json.loads(line)
        if o.get("event") == "episode_done" and o.get("task_id"):
            arm = o.get("arm") or "unknown"
            hits[o["task_id"]].add(f"{label} ({arm})")
    return hits


def is_mech_applicable_static(app: str, evaluator_func: str) -> bool:
    """Assign mechanism_applicable strictly from static OSWorld task properties.

    Uses ONLY static task metadata (`app`, `evaluator_func`). Never reads A0 outcomes,
    baseline pass rates, valid slot counts, or profiles.
    """
    app_l = (app or "").lower()
    ev_l = (evaluator_func or "").lower()
    if app_l in ("os", "base_setup"):
        return True
    return any(
        k in ev_l
        for k in (
            "gsettings",
            "dconf",
            "gnome",
            "xdg",
            "check_include_exclude_cmd",
            "run_command",
            "is_expected_active_tab",
        )
    )


def mcnemar_power(n: int, p10: float, p01: float, alpha: float = 0.05) -> float:
    power = 0.0
    p00 = 1.0 - p10 - p01
    for b in range(n + 1):
        for c in range(n - b + 1):
            m = b + c
            if m == 0:
                continue
            k = min(b, c)
            pval = min(1.0, 2.0 * sum(math.comb(m, i) * (0.5 ** m) for i in range(k + 1)))
            if pval < alpha and b > c:
                prob = (
                    (math.factorial(n) / (math.factorial(b) * math.factorial(c) * math.factorial(n - b - c)))
                    * (p10 ** b)
                    * (p01 ** c)
                    * (p00 ** (n - b - c))
                )
                power += prob
    return round(power, 4)


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def clustered_paired_power(
    n_tasks: int,
    reps: int,
    p10: float,
    p01: float,
    rho: float,
    alpha: float = 0.05,
) -> dict:
    """Two-sided normal-approximation power for paired per-task mean differences with R reps and intra-task correlation rho."""
    delta = p10 - p01
    var_single = p10 + p01 - delta * delta
    deff = 1.0 + (reps - 1) * rho
    n_eff = (n_tasks * reps) / deff
    se = math.sqrt((var_single / (n_tasks * reps)) * deff)
    z_crit = 1.959963984540054  # two-sided alpha=0.05
    if se <= 0:
        pw = 1.0 if delta != 0 else 0.0
    else:
        ncp = abs(delta) / se
        pw = (1.0 - _norm_cdf(z_crit - ncp)) + _norm_cdf(-z_crit - ncp)
    return {
        "n_tasks": n_tasks,
        "reps": reps,
        "rho": rho,
        "design_effect": round(deff, 3),
        "n_eff": round(n_eff, 2),
        "p10": p10,
        "p01": p01,
        "delta": round(delta, 4),
        "se": round(se, 4),
        "power_two_sided": round(pw, 4),
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tasks_361: dict[str, dict] = {}
    with (DOSSIER_DIR / "dati/task.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            tasks_361[r["task_id"]] = r
    assert len(tasks_361) == 361

    e1_raw = json.loads((DOSSIER_DIR / "campioni/insieme_conferma.json").read_text(encoding="utf-8"))
    e1_ids = {t["task_id"] if isinstance(t, dict) else t for t in e1_raw["task"]}
    assert len(e1_ids) == 55

    p3 = json.loads((REPO_ROOT / "benchmarks/osworld/data/phase3_sets.json").read_text(encoding="utf-8"))["sets"]
    p3_sets: dict[str, set[str]] = {
        k: {x["id"] if isinstance(x, dict) else str(x) for x in (v.get("tasks") or [])}
        for k, v in p3.items()
    }

    pilot_proto = json.loads((PILOT_DIR / "protocol_frozen.json").read_text(encoding="utf-8"))
    pilot_ids = {t["task_id"] for t in pilot_proto["pilot_tasks"]}
    smoke_ids = {pilot_proto["smoke_runs"]["task_id"]}

    gen1_arms = load_manifest_task_arms(PILOT_DIR / "screening_block1_manifest.jsonl", "general_screening_b1")
    gen2_arms = load_manifest_task_arms(PILOT_DIR / "screening_block2_manifest.jsonl", "general_screening_b2")
    foc_arms = load_manifest_task_arms(PILOT_DIR / "focused_screening_manifest.jsonl", "focused_screening")
    gen_scr_ids = set(gen1_arms) | set(gen2_arms)
    foc_scr_ids = set(foc_arms)

    arl_audit = json.loads((ARL_DIR / "audit_set_frozen.json").read_text(encoding="utf-8"))
    arl_calib_ids = {e["task_id"] for e in arl_audit["calibration"]}
    arl_verify_ids = {e["task_id"] for e in arl_audit["verification"]}

    img3_root = REPO_ROOT / "benchmarks/osworld/results/agent_computer_gpt6astra_max_codex01534_protocol361img3_official"
    img3_ids = {d.name for d in img3_root.iterdir() if d.is_dir()} if img3_root.exists() else set()

    # Exact 23 historical tool-surface violation tasks (from frozen tentativi.csv)
    viol_tasks: set[str] = set()
    viol_slots_by_task: Counter = Counter()
    with (DOSSIER_DIR / "dati/tentativi.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["valido"] == "1" and r["verdetto"] == "FAILURE" and r["tool_non_computer_nomi"].strip():
                viol_tasks.add(r["task_id"])
                viol_slots_by_task[r["task_id"]] += 1
    assert len(viol_tasks) == 23

    design_sets = (
        p3_sets.get("classF", set())
        | p3_sets.get("classP", set())
        | p3_sets.get("infeasible", set())
        | pilot_ids
        | smoke_ids
        | arl_calib_ids
    )
    eval_sets = (
        p3_sets.get("controls", set())
        | p3_sets.get("heldoutH", set())
        | p3_sets.get("heldoutP", set())
        | p3_sets.get("heldoutPsat", set())
        | p3_sets.get("heldoutC", set())
        | p3_sets.get("heldoutCsat", set())
        | gen_scr_ids
        | foc_scr_ids
        | arl_verify_ids
    )

    rows = []
    stratum_status = Counter()
    fresh_by_stratum_app = {"mechanism_applicable": Counter(), "no_harm": Counter()}
    reusable_eval_mech_by_app = Counter()
    eval14_audit = []
    fresh20_list = []

    for tid in sorted(tasks_361):
        tr = tasks_361[tid]
        app = tr["app"]
        ev_func = tr.get("evaluator_func") or ""
        valid_slots = int(tr["slot_validi"])
        succ = int(tr["success"])
        fail = int(tr["failure"])
        infeasible = int(tr["infattibile"])
        in_e1 = tid in e1_ids

        # Strictly static task properties only (verified independent of A0 outcomes)
        m_stratum = "mechanism_applicable" if is_mech_applicable_static(app, ev_func) else "no_harm"

        p3_tags = sorted(k for k, s in p3_sets.items() if tid in s)
        exp_tags = []
        if tid in pilot_ids: exp_tags.append("pilot_3arms")
        if tid in smoke_ids: exp_tags.append("smoke")
        if tid in gen_scr_ids: exp_tags.append("general_screening")
        if tid in foc_scr_ids: exp_tags.append("focused_screening")
        if tid in arl_calib_ids: exp_tags.append("arl_calib")
        if tid in arl_verify_ids: exp_tags.append("arl_verify")
        if tid in img3_ids: exp_tags.append("protocol361img3_A0")

        if in_e1:
            status = "partially_exposed_E1"
        elif tid in design_sets:
            status = "used_for_design"
        elif tid in eval_sets:
            status = "used_for_evaluation"
        elif valid_slots > 0:
            status = "baseline_only"
        else:
            status = "unexposed"

        stratum_status[(m_stratum, status)] += 1
        if status == "baseline_only":
            fresh_by_stratum_app[m_stratum][app] += 1
        elif status == "used_for_evaluation" and m_stratum == "mechanism_applicable":
            reusable_eval_mech_by_app[app] += 1

        if m_stratum == "mechanism_applicable" and status in ("baseline_only", "unexposed"):
            fresh20_list.append({
                "task_id": tid,
                "app": app,
                "evaluator_func": ev_func,
                "exposure_status": status,
                "infeasible_flag": infeasible,
            })

        if m_stratum == "mechanism_applicable" and status == "used_for_evaluation":
            exp_details = []
            exposed_e1card2 = False
            for tag in p3_tags:
                info = PHASE3_SET_EXPOSURE.get(tag)
                if info:
                    exp_details.append(f"phase3:{tag} -> {info['experiments_arms']}")
                    if info["exposed_to_e1card2_text"]:
                        exposed_e1card2 = True
            for hdict in (gen1_arms, gen2_arms, foc_arms):
                if tid in hdict:
                    exp_details.extend(sorted(hdict[tid]))
            if tid in arl_verify_ids:
                exp_details.append("arl_verify (offline A0 trajectory replay)")
            if tid in img3_ids:
                exp_details.append("protocol361img3_A0 (A0)")
            eval14_audit.append({
                "task_id": tid,
                "app": app,
                "evaluator_func": ev_func,
                "phase3_sets": p3_tags,
                "experiments_and_arms": exp_details,
                "exposed_to_e1card2_text": exposed_e1card2,
                "counts_as_independent_confirmation": not exposed_e1card2,
            })

        rows.append({
            "task_id": tid,
            "app": app,
            "mechanism_stratum": m_stratum,
            "infeasible_flag": infeasible,
            "baseline_valid_slots": valid_slots,
            "baseline_success": succ,
            "baseline_failure": fail,
            "baseline_profile": tr.get("profilo", ""),
            "in_E1_55": int(in_e1),
            "historical_tool_violation": int(tid in viol_tasks),
            "phase3_sets": ";".join(p3_tags),
            "post_baseline_usage": ";".join(exp_tags),
            "exposure_status": status,
        })

    assert len(fresh20_list) == 20
    assert len(eval14_audit) == 14
    n_eval14_e1card2 = sum(1 for x in eval14_audit if x["exposed_to_e1card2_text"])
    n_eval14_indep = sum(1 for x in eval14_audit if x["counts_as_independent_confirmation"])
    assert n_eval14_e1card2 == 4 and n_eval14_indep == 10

    with (OUT_DIR / "exposure_registry_361.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # Non-E1 historical cost distribution by stratum
    costs_by_st = {"mechanism_applicable": [], "no_harm": [], "all": []}
    for sysname in (
        "agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_official",
        "agent_computer_gpt6astra_max_codex01534_protocol361img3_official",
    ):
        root = REPO_ROOT / "benchmarks/osworld/results" / sysname
        if not root.exists():
            continue
        for rp in root.glob("*/run_*/result.json"):
            tid = rp.parent.parent.name
            if tid in e1_ids:
                continue
            r = json.loads(rp.read_text(encoding="utf-8"))
            c = r.get("agent_estimated_api_cost_usd")
            if c is None or float(c) <= 0:
                continue
            c = float(c)
            tr = tasks_361.get(tid)
            st = (
                "mechanism_applicable"
                if (tr and is_mech_applicable_static(tr["app"], tr.get("evaluator_func") or ""))
                else "no_harm"
            )
            costs_by_st[st].append(c)
            costs_by_st["all"].append(c)

    rng = random.Random(20261126)
    cost_stats = {}
    for k, vals in costs_by_st.items():
        vals.sort()
        n = len(vals)
        mean = sum(vals) / n
        boots = sorted(sum(rng.choices(vals, k=n)) / n for _ in range(2000))
        cost_stats[k] = {
            "n_runs": n,
            "mean_usd": round(mean, 4),
            "ci95_mean_usd": [round(boots[50], 4), round(boots[1950], 4)],
            "median_usd": round(vals[n // 2], 4),
            "iqr_usd": [round(vals[n // 4], 4), round(vals[(3 * n) // 4], 4)],
        }

    # Exact two-sided McNemar power (R = 1)
    power_table = [
        {"stage": "Mech test full (n=34, 1 rep, strong)", "n": 34, "p10": 0.35, "p01": 0.02, "power": mcnemar_power(34, 0.35, 0.02)},
        {"stage": "Mech test full (n=34, 1 rep, moderate)", "n": 34, "p10": 0.25, "p01": 0.03, "power": mcnemar_power(34, 0.25, 0.03)},
        {"stage": "Mech test independent of e1card2 (n=30, 1 rep, strong)", "n": 30, "p10": 0.35, "p01": 0.02, "power": mcnemar_power(30, 0.35, 0.02)},
        {"stage": "Mech test independent of e1card2 (n=30, 1 rep, moderate)", "n": 30, "p10": 0.25, "p01": 0.03, "power": mcnemar_power(30, 0.25, 0.03)},
        {"stage": "Mech test fresh/unexposed only (n=20, 1 rep, strong)", "n": 20, "p10": 0.35, "p01": 0.02, "power": mcnemar_power(20, 0.35, 0.02)},
        {"stage": "Mech test fresh/unexposed only (n=20, 1 rep, moderate)", "n": 20, "p10": 0.25, "p01": 0.03, "power": mcnemar_power(20, 0.25, 0.03)},
        {"stage": "No-harm stratum (n=20, detect harm p01=0.20)", "n": 20, "p10": 0.02, "p01": 0.20, "power": mcnemar_power(20, 0.20, 0.02)},
        {"stage": "E1 mech stratum only (n=5, 1 rep)", "n": 5, "p10": 0.40, "p01": 0.02, "power": mcnemar_power(5, 0.40, 0.02)},
        {"stage": "E1 full (n=55, 1 rep, +4pp)", "n": 55, "p10": 0.05, "p01": 0.01, "power": mcnemar_power(55, 0.05, 0.01)},
        {"stage": "E1 full (n=55, 1 rep, +8pp)", "n": 55, "p10": 0.10, "p01": 0.02, "power": mcnemar_power(55, 0.10, 0.02)},
    ]

    # Clustered power with intra-task correlation rho for R=2 repetitions
    clustered_power_r2 = [
        clustered_paired_power(34, 2, 0.25, 0.03, rho) for rho in (0.0, 0.5, 0.8, 1.0)
    ] + [
        clustered_paired_power(55, 2, 0.10, 0.02, rho) for rho in (0.0, 0.5, 0.8, 1.0)
    ] + [
        clustered_paired_power(55, 2, 0.05, 0.01, rho) for rho in (0.0, 0.5, 0.8, 1.0)
    ]

    # Violation 23-task summary for A0-clean-H1
    viol_by_status = Counter(
        next(r["exposure_status"] for r in rows if r["task_id"] == t) for t in viol_tasks
    )
    viol_by_stratum = Counter(
        next(r["mechanism_stratum"] for r in rows if r["task_id"] == t) for t in viol_tasks
    )

    summary = {
        "total_tasks": 361,
        "mechanism_definition_verification": {
            "uses_only_static_task_properties": True,
            "fields_used": ["app", "evaluator_func"],
            "uses_a0_outcomes": False,
        },
        "stratum_totals": {
            "mechanism_applicable": sum(v for (s, _), v in stratum_status.items() if s == "mechanism_applicable"),
            "no_harm": sum(v for (s, _), v in stratum_status.items() if s == "no_harm"),
        },
        "counts_by_stratum_and_status": {f"{s}__{st}": v for (s, st), v in sorted(stratum_status.items())},
        "fresh_baseline_only_non_E1": {
            "mechanism_applicable_total": sum(fresh_by_stratum_app["mechanism_applicable"].values()),
            "mechanism_applicable_by_app": dict(fresh_by_stratum_app["mechanism_applicable"]),
            "no_harm_total": sum(fresh_by_stratum_app["no_harm"].values()),
            "no_harm_by_app": dict(fresh_by_stratum_app["no_harm"]),
        },
        "mech_test_34_breakdown": {
            "total": 34,
            "fresh_or_unexposed": 20,
            "used_for_evaluation": 14,
            "used_for_evaluation_independent_of_e1card2": n_eval14_indep,
            "used_for_evaluation_exposed_to_e1card2_text": n_eval14_e1card2,
            "total_independent_of_e1card2": 20 + n_eval14_indep,
            "eval14_audit": eval14_audit,
            "fresh20_tasks": fresh20_list,
        },
        "a0_clean_h1_23_violation_tasks": {
            "total_tasks": len(viol_tasks),
            "non_E1_tasks": sum(1 for t in viol_tasks if t not in e1_ids),
            "E1_tasks": sum(1 for t in viol_tasks if t in e1_ids),
            "by_exposure_status": dict(viol_by_status),
            "by_stratum": dict(viol_by_stratum),
            "task_ids": sorted(viol_tasks),
            "E1_task_ids": sorted(t for t in viol_tasks if t in e1_ids),
        },
        "historical_cost_non_E1_pkgfix3": cost_stats,
        "stratum_power_table": power_table,
        "clustered_power_r2_table": clustered_power_r2,
    }
    (OUT_DIR / "exposure_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("POWER_TABLE:")
    print(json.dumps(power_table, indent=2))
    print("CLUSTERED_R2:")
    print(json.dumps(clustered_power_r2, indent=2))
    print("COST_STATS:")
    print(json.dumps(cost_stats, indent=2))


if __name__ == "__main__":
    main()
