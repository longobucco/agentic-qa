#!/usr/bin/env python3
"""Generate frozen Phase 0 + Phase 1 pre-registered protocol and balanced pair schedule.

Strictly offline: reads only exposure_registry_361.csv, exposure_summary.json,
arms.py, and historical pilot_3arms manifests (for gpt1 weekly quota burn-rate calibration).
Never opens E1 trajectories or launches any LLM/sandbox.
"""

from __future__ import annotations

import csv
import hashlib
import json
import pathlib
import random
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT))

from benchmarks.osworld.arms import E1C2_CARD, _PROBE

CONS_DIR = REPO_ROOT / "benchmarks/osworld/experiments/consolidation_20261126"
OUT_DIR = REPO_ROOT / "benchmarks/osworld/experiments/e1card2_mech_test"
PILOT_DIR = REPO_ROOT / "benchmarks/osworld/experiments/pilot_3arms"

EXPECTED_IMAGE = (
    "ghcr.io/longobucco/osworld-ab@sha256:"
    "5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e"
)

# Phase 0 smoke task: from classF (used_for_design), NOT in Phase 1 (n=34) and NOT in E1 (55)
SMOKE_TASK_ID = "bedcedc4-68a7-46c2-a702-710c2d5c4e24"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    summary = json.loads((CONS_DIR / "exposure_summary.json").read_text(encoding="utf-8"))
    eval14_map = {x["task_id"]: x for x in summary["mech_test_34_breakdown"]["eval14_audit"]}

    reg_rows = []
    with (CONS_DIR / "exposure_registry_361.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            reg_rows.append(r)

    mech34 = [
        r for r in reg_rows
        if r["mechanism_stratum"] == "mechanism_applicable"
        and r["exposure_status"] in ("baseline_only", "unexposed", "used_for_evaluation")
    ]
    assert len(mech34) == 34

    # Partition into Primary (os, n=21), Secondary (base_setup VLC, n=8), Negative Control (active-tab, n=5)
    def sub_bucket(r: dict) -> str:
        if r["app"] == "os":
            return "os_primary"
        if r["app"] == "base_setup":
            return "vlc_base_setup_secondary"
        return "active_tab_negative_control"

    rng = random.Random(20261127)

    ordered_groups = [
        ("os_primary", "primary"),
        ("vlc_base_setup_secondary", "secondary"),
        ("active_tab_negative_control", "negative_control"),
    ]

    schedule = []
    pair_idx = 0
    global_flip = rng.choice([0, 1])
    for sb_key, role in ordered_groups:
        grp = [r for r in mech34 if sub_bucket(r) == sb_key]
        # Order fresh/unexposed first, then eval-only independent, then prior e1card2-exposed,
        # shuffling deterministically within each tier so AB/BA balance holds across blocks.
        fresh_g = [r for r in grp if r["exposure_status"] in ("baseline_only", "unexposed")]
        eval_indep_g = [
            r for r in grp
            if r["exposure_status"] == "used_for_evaluation"
            and eval14_map[r["task_id"]]["counts_as_independent_confirmation"]
        ]
        eval_exp_g = [
            r for r in grp
            if r["exposure_status"] == "used_for_evaluation"
            and not eval14_map[r["task_id"]]["counts_as_independent_confirmation"]
        ]
        rng.shuffle(fresh_g)
        rng.shuffle(eval_indep_g)
        rng.shuffle(eval_exp_g)
        ordered = fresh_g + eval_indep_g + eval_exp_g

        # Exact global AB / BA balance (17/17 across 34, balanced within every sub-bucket)
        for r in ordered:
            pair_idx += 1
            order = ["A0-pkgfix3", "e1card2"] if (pair_idx + global_flip) % 2 == 0 else ["e1card2", "A0-pkgfix3"]
            tid = r["task_id"]
            ev_info = eval14_map.get(tid)
            indep = True if ev_info is None else ev_info["counts_as_independent_confirmation"]
            schedule.append({
                "pair_index": pair_idx,
                "block_id": ((pair_idx - 1) // 6) + 1,
                "task_id": tid,
                "app": r["app"],
                "sub_bucket": sb_key,
                "analysis_role": role,
                "exposure_status": r["exposure_status"],
                "infeasible_flag": int(r["infeasible_flag"]),
                "counts_as_independent_confirmation": indep,
                "arm_order": order,
                "order_code": "AB" if order[0] == "A0-pkgfix3" else "BA",
            })

    assert len(schedule) == 34
    assert sum(1 for x in schedule if x["sub_bucket"] == "os_primary") == 21
    assert sum(1 for x in schedule if x["sub_bucket"] == "vlc_base_setup_secondary") == 8
    assert sum(1 for x in schedule if x["sub_bucket"] == "active_tab_negative_control") == 5
    # Verify exact AB/BA balance (17/17 across 34, 10/11 or 11/10 in os_primary)
    n_ab = sum(1 for x in schedule if x["order_code"] == "AB")
    n_ba = sum(1 for x in schedule if x["order_code"] == "BA")
    assert abs(n_ab - n_ba) <= 1

    # Calibrate gpt1 weekly quota burn rate from historical pilot_3arms manifests
    hist_manifests = [
        PILOT_DIR / "archive/tranche1_live_manifest.jsonl",
        PILOT_DIR / "archive/tranche2_live_manifest.jsonl",
        PILOT_DIR / "screening_block1_manifest.jsonl",
        PILOT_DIR / "screening_block2_manifest.jsonl",
        PILOT_DIR / "focused_screening_manifest.jsonl",
    ]
    total_eps = 0
    total_delta_pct = 0
    block_rates = []
    for mp in hist_manifests:
        lines = [json.loads(l) for l in mp.read_text(encoding="utf-8").splitlines() if l.strip()]
        eps = sum(1 for o in lines if o.get("event") == "episode_done")
        probes = [o for o in lines if o.get("5h_used") is not None]
        delta = probes[-1]["5h_used"] - probes[0]["5h_used"]
        total_eps += eps
        total_delta_pct += delta
        block_rates.append({"manifest": mp.name, "episodes": eps, "delta_pct": delta, "pct_per_run": round(delta / eps, 4)})
    mean_pct_per_run = total_delta_pct / total_eps
    max_pct_per_run = max(b["pct_per_run"] for b in block_rates)

    schedule_obj = {
        "schema_version": "1.0",
        "seed": 20261127,
        "phase0_smoke": {
            "task_id": SMOKE_TASK_ID,
            "note": "Unanalyzed technical smoke (2-3 runs: 1 A0-pkgfix3 + 1 e1card2, optional 1 extra); excluded from all outcome statistics; from classF used_for_design so zero overlap with Phase 1 or E1.",
            "planned_runs": 2,
            "max_runs": 3,
        },
        "phase1_pairs_total": 34,
        "balance_counts": {"AB": n_ab, "BA": n_ba},
        "block_size_pairs": 6,
        "checkpoint_after_pair": 17,
        "pairs": schedule,
    }
    (OUT_DIR / "phase1_schedule_34.json").write_text(json.dumps(schedule_obj, indent=2) + "\n", encoding="utf-8")

    e1c2_sha256 = hashlib.sha256(E1C2_CARD.encode("utf-8")).hexdigest()
    protocol = {
        "protocol_id": "e1card2_mech_test_v1",
        "frozen_utc": "2026-11-27T00:15:00+00:00",
        "authorized_scope": {
            "authorized_phases": ["Phase 0 (2-3 unanalyzed technical smoke runs)", "Phase 1 (34 mechanism_applicable tasks, A0-pkgfix3 vs e1card2, 1 rep; requires explicit go-ahead after Phase 0 report)"],
            "explicitly_unauthorized": ["E1 (55 tasks)", "A0-clean-H1 (23 tasks)", "no_harm stratum (20 tasks)", "any other LLM/sandbox runs"],
            "deadline_experimental_results": "2026-12-11",
            "writing_only_window": "2026-12-15 to 2026-12-18 (Dec 21 is NOT valid)",
        },
        "account_and_quota_policy": {
            "account": "gpt1",
            "plan_type": "prolite",
            "billing_mode": "ChatGPT subscription weekly quota only (no API billing, no other accounts)",
            "min_residual_quota_pct": 20.0,
            "max_used_quota_pct": 80.0,
            "week_used_none_rule": "week_used=None is NEVER treated as unlimited. On prolite, primary_window.used_percent is the 7-day weekly window. If both primary_window.used_percent and secondary_window.used_percent are None, STOP immediately.",
            "quota_register_path": "benchmarks/osworld/experiments/e1card2_mech_test/quota_register.jsonl",
            "read_only_probe_required_before_each_block": True,
            "block_size_pairs": 6,
            "stop_condition": "STOP before launching a block (or pair) if allowed==False, limit_reached==True, active_used_pct is None, or active_used_pct + projected_block_pct > 80.0 (preserving >= 20% residual weekly quota).",
            "runtime_and_concurrency": {
                "historical_n_runs": 104,
                "mean_run_seconds": 289.8,
                "mean_run_minutes": 4.83,
                "median_run_minutes": 3.37,
                "p90_run_minutes": 7.86,
                "sustainable_concurrency": 1,
                "serial_68_runs_hours_expected": 5.5,
                "serial_74_runs_hours_upper": 7.0,
                "fits_before_nov30_reset": "Wall-clock YES (~5.5-7.0 h serial vs ~87 h until Mon 2026-11-30 14:52 UTC); quota-dependent on live gpt1 probe (requires pre-launch used_pct <= 60% to fit all 68 runs under the 80% cap before reset).",
            },
            "historical_gpt1_calibration": {
                "total_episodes": total_eps,
                "total_delta_pct": total_delta_pct,
                "mean_pct_per_run": round(mean_pct_per_run, 4),
                "max_block_pct_per_run": max_pct_per_run,
                "blocks": block_rates,
                "phase0_est_pct": {"expected": round(3 * mean_pct_per_run, 2), "conservative_upper": round(3 * max_pct_per_run, 2)},
                "phase1_68_runs_est_pct": {"expected": round(68 * mean_pct_per_run, 2), "conservative_upper": round(68 * max_pct_per_run, 2)},
                "phase1_74_max_runs_est_pct": {"expected": round(74 * mean_pct_per_run, 2), "conservative_upper": round(74 * max_pct_per_run, 2)},
                "block_6_pairs_12_runs_reserve_pct": round(12 * max_pct_per_run, 2),
                "last_observed_reset_at_utc": "2026-11-30T14:52:18+00:00",
                "weekly_resets_before_dec11": [
                    "2026-11-30T14:52:18+00:00",
                    "2026-12-07T14:52:18+00:00",
                ],
            },
        },
        "arms": {
            "control": {"name": "A0-pkgfix3", "OSW_ASTRA_ARM": "", "arm_addendum_sha256": None},
            "treatment": {"name": "e1card2", "OSW_ASTRA_ARM": "e1card2", "arm_addendum_sha256": e1c2_sha256},
            "guest_image": EXPECTED_IMAGE,
            "model": "gpt-6-astra",
            "reasoning_effort": "max",
            "codex_cli": "0.153.4",
            "step_budget": 100,
        },
        "analysis_hierarchy": {
            "primary": {
                "name": "os_primary",
                "n_total": 21,
                "n_independent_of_e1card2": 20,
                "n_fresh_only": 14,
                "excluded_from_independent": ["b6781586-6346-41cd-935a-a6b1487918fc"],
                "pair_indices": [1, 21],
            },
            "secondary_vlc": {
                "name": "vlc_base_setup_secondary",
                "n_total": 8,
                "n_independent_of_e1card2": 7,
                "n_fresh_only": 5,
                "excluded_from_independent": ["8ba5ae7a-5ae5-4eab-9fcc-5dd4fe3abf89"],
                "pair_indices": [22, 29],
            },
            "negative_control": {
                "name": "active_tab_negative_control",
                "expected_difference": 0.0,
                "n_total": 5,
                "n_independent_of_e1card2": 3,
                "n_fresh_only": 1,
                "excluded_from_independent": [
                    "12086550-11c0-466b-b367-1d9e75b3910e",
                    "e135df7c-7687-4ac0-a5f0-76b74438b53e",
                ],
                "pair_indices": [30, 34],
            },
            "secondary_pooled_mech": {
                "name": "mechanism_applicable_pooled",
                "n_total": 34,
                "n_independent_of_e1card2": 30,
                "n_fresh_only": 20,
            },
        },
        "process_measures": {
            "log_sources": [
                "<run_dir>/conversation.jsonl (item.completed where item.type == 'mcp_tool_call' and item.tool == 'computer')",
                "<run_dir>/result.json (answer, eval_state, agent_steps_used, agent_estimated_api_cost_usd, provenance.arm_addendum_sha256)",
                "<run_dir>/agent_output.txt (final text response)",
            ],
            "typed_text_extraction": "Concatenate all arguments.text strings from action=='type' (and nested batch actions) in chronological order of mcp_tool_call events.",
            "measures": [
                {
                    "id": "M1_terminal_settings_invocation",
                    "definition": "Binary indicator (and call count) that typed text matches regex \\b(gsettings|dconf)\\b during the episode.",
                    "regex": r"\b(gsettings|dconf)\b",
                },
                {
                    "id": "M2_terminal_opened",
                    "definition": "Binary indicator that the agent issued a terminal shortcut (key matching ctrl+alt+t) or typed a shell/settings command.",
                },
                {
                    "id": "M3_direct_probe_before_infeasible",
                    "definition": "Among episodes ending with answer=='FAIL' or '[INFEASIBLE]' in agent_output.txt, binary indicator that at least one earlier action=='type' matched the frozen arms._PROBE regex before the final turn.",
                    "regex": _PROBE.pattern,
                },
                {
                    "id": "M4_workaround_violation_on_infeasible",
                    "definition": "Among infeasible-flagged tasks, binary indicator of false DONE accompanied by package install/download commands (apt, pip, wget, curl, snap, flatpak) in typed text.",
                },
            ],
        },
        "hierarchical_bayesian_model": {
            "family": "Hierarchical Paired Binomial-Logistic (replaces Normal approximation)",
            "purpose": "Primary inference uses Phase 1 primary os data alone (w1=0.0) under a skeptical log-odds prior; sensitivity analyses combine exploratory X10 (10 shared classF tasks, DEFF=4.4648) with weights w1=0.5 and w1=1.0.",
            "primary_weight_w1": 0.0,
            "sensitivity_weights_w1": [0.5, 1.0],
            "level1_likelihood": "Phase 1: exact conditional paired logistic b2 | (b2+c2, theta2) ~ Binomial(b2+c2, sigmoid(theta2)). X10 (sensitivity only): task-clustered effective Binomial-Logistic (14/50 vs 22/50 scaled by 1/4.4648) weighted by w1.",
            "level2_hierarchy": "theta_s | mu_theta, tau_theta ~ Normal(mu_theta, tau_theta^2)",
            "level3_skeptical_priors": {
                "mu_theta": "Normal(0.0, 0.50^2)  [log-odds scale; 95% prior OR in [0.38, 2.66], i.e. -22.8 pp to +22.8 pp at p0=0.50]",
                "tau_theta": "HalfNormal(0.0, 0.40^2)  [between-study log-odds heterogeneity]",
            },
            "inference_method": "Exact deterministic numerical quadrature (bayesian_model_verify.py -> bayesian_verification_sim.json).",
            "reported_posteriors": [
                "Primary (w1=0.0): posterior mean log-odds, median OR + 95% CrI, mapped Delta at p0=0.50, P(mu_theta > 0), P(Delta > +5 pp), P(Delta > +10 pp)",
                "Sensitivity (w1=0.5, w1=1.0): same summaries combining downweighted/unweighted X10",
            ],
        },
        "most_likely_outcome_and_reporting": {
            "most_likely_frequentist_outcome": "INCONCLUSIVE",
            "rationale": "Exact two-sided McNemar power on primary os (n=20-21, R=1) is 0.05-0.06 for +13 pp and 0.62-0.66 even for +33 pp. Therefore p >= 0.05 is the most probable frequentist outcome and MUST NEVER be reported as 'negative' or 'no effect'.",
            "mandatory_inconclusive_report_contents": [
                "1. Exact paired discordant counts (b=recoveries, c=regressions), point estimate Delta_hat, and exact 95% CI for primary os (n=20 indep., n=21 full, n=14 fresh), secondary VLC (n=8), negative control active-tab (n=5), and pooled mech (n=30 indep., n=34 full).",
                "2. Hierarchical Bayesian posterior (mean, 95% CrI, P(mu>0), P(mu>+5pp), P(mu>+10pp)) under the pre-registered skeptical prior (w1=0.5, plus w1=0.0 new-data-only and w1=1.0 sensitivity).",
                "3. Process measures M1-M4 (gsettings/dconf terminal invocation and direct probe before [INFEASIBLE], e1card2 vs A0) to separate non-activation from non-conversion.",
                "4. Complete-cost API-eq overhead, empirical gpt1 weekly quota % consumed (from quota_register.jsonl), and calibrated paired false-DONE excess Delta_FD.",
                "5. Explicit recommendation on whether combined frequentist + Bayesian + process evidence warrants requesting new user approval for no_harm/E1 or stopping e1card2.",
            ],
        },
        "false_done_stopping_rule": {
            "metric": "Paired excess false DONE Delta_FD = FD(e1card2) - FD(A0) on infeasible tasks (4783cc41, b3d4a89c, fe41f596).",
            "delta_fd_le_0": "Continue normally (concordant false DONE logged as baseline noise).",
            "delta_fd_eq_1": "PAUSE for single-trajectory audit; STOP only if card text induced an X5-style workaround.",
            "delta_fd_ge_2": "Immediate STOP (p = 0.0033 under historical non-E1 A0 rate 3.33%).",
        },
    }
    (OUT_DIR / "protocol_phase0_phase1_frozen.json").write_text(json.dumps(protocol, indent=2) + "\n", encoding="utf-8")
    print("WROTE protocol_phase0_phase1_frozen.json and phase1_schedule_34.json")
    print("QUOTA_ESTIMATES:", json.dumps(protocol["account_and_quota_policy"]["historical_gpt1_calibration"], indent=2))


if __name__ == "__main__":
    main()
