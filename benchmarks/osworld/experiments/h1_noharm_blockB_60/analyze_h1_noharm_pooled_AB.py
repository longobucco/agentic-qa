#!/usr/bin/env python3
"""
Pre-registered Pooled A + B Non-Inferiority Analysis for A0-clean-H1 No-Harm.

Reads:
  - Block A manifest: benchmarks/osworld/experiments/h1_noharm_48/h1_noharm_manifest.jsonl
  - Block B manifest: benchmarks/osworld/experiments/h1_noharm_blockB_60/h1_noharm_blockB_manifest.jsonl

Computes:
  - Primary non-inferiority: pooled A+B paired pass-rate diff (H1 - A0),
    Wald 95% CI, paired bootstrap 95% CI (10,000 resamples, seed=20261202),
    exact McNemar p-value; non-inferiority iff lower 95% CI > -10.0 pp.
  - E1 launch gate: pooled point estimate >= -5.0 pp (subject to PI approval).
  - Secondary endpoint: pooled paired tool-surface violation rate (H1 - A0).
  - Per-arm 429s, relaunches, duration, steps, API-eq cost, Delta_FD, contamination.
  - Sensitivity analyses: (a) no-relaunch pairs only (with short-episode selection
    caveat), (b) excluding Block B Pair 53 (transient harness_dirty=true from
    parallel o3_full_361_pkgfix2 commit).
"""
from __future__ import annotations

import json
import math
import random
import statistics
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
BLOCKA_MANIFEST = (
    REPO_ROOT / "benchmarks/osworld/experiments/h1_noharm_48/h1_noharm_manifest.jsonl"
)
BLOCKB_DIR = Path(__file__).resolve().parent
BLOCKB_MANIFEST = BLOCKB_DIR / "h1_noharm_blockB_manifest.jsonl"
REPORT_MD = BLOCKB_DIR / "H1_NOHARM_POOLED_AB_REPORT.md"
SUMMARY_JSON = BLOCKB_DIR / "h1_noharm_pooled_AB_summary.json"


def exact_mcnemar_p(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) * (0.5 ** n) for i in range(0, k + 1)) * 2.0
    return min(1.0, p)


def paired_stats(pairs: list[dict], seed: int = 20261202) -> dict:
    n = len(pairs)
    if n == 0:
        return {"n": 0}
    a0_pass = sum(1 for p in pairs if p["a0_pass"])
    h1_pass = sum(1 for p in pairs if p["h1_pass"])
    rec = sum(1 for p in pairs if (not p["a0_pass"]) and p["h1_pass"])
    reg = sum(1 for p in pairs if p["a0_pass"] and (not p["h1_pass"]))
    both_p = sum(1 for p in pairs if p["a0_pass"] and p["h1_pass"])
    both_f = sum(1 for p in pairs if (not p["a0_pass"]) and (not p["h1_pass"]))

    diffs = [(1 if p["h1_pass"] else 0) - (1 if p["a0_pass"] else 0) for p in pairs]
    diff = (h1_pass - a0_pass) / n
    # Paired Wald SE: sqrt((b + c - (b - c)^2 / n)) / n
    var_num = (rec + reg) - ((rec - reg) ** 2) / n
    se = math.sqrt(max(0.0, var_num)) / n
    ci_lo = diff - 1.959963984540054 * se
    ci_hi = diff + 1.959963984540054 * se

    # Bootstrap 95% CI (percentile)
    rng = random.Random(seed)
    boots = sorted(
        sum(rng.choices(diffs, k=n)) / n for _ in range(10000)
    )
    boot_lo = boots[250]
    boot_hi = boots[9750]

    # Violations
    a0_viol = sum(1 for p in pairs if p["a0_viol"])
    h1_viol = sum(1 for p in pairs if p["h1_viol"])
    v_b = sum(1 for p in pairs if (not p["a0_viol"]) and p["h1_viol"])
    v_c = sum(1 for p in pairs if p["a0_viol"] and (not p["h1_viol"]))

    # Cost & duration & steps (valid episodes)
    a0_costs = [p["a0_cost"] for p in pairs if p["a0_cost"] is not None]
    h1_costs = [p["h1_cost"] for p in pairs if p["h1_cost"] is not None]
    a0_cost_sum = sum(a0_costs)
    h1_cost_sum = sum(h1_costs)
    cost_pct = ((h1_cost_sum - a0_cost_sum) / a0_cost_sum * 100.0) if a0_cost_sum > 0 else 0.0

    a0_wall = [p["a0_wall"] for p in pairs if p["a0_wall"] is not None]
    h1_wall = [p["h1_wall"] for p in pairs if p["h1_wall"] is not None]
    a0_steps = [p["a0_steps"] for p in pairs if p["a0_steps"] is not None]
    h1_steps = [p["h1_steps"] for p in pairs if p["h1_steps"] is not None]

    return {
        "n": n,
        "a0_pass": a0_pass,
        "h1_pass": h1_pass,
        "a0_rate": a0_pass / n,
        "h1_rate": h1_pass / n,
        "recoveries_b": rec,
        "regressions_c": reg,
        "both_pass": both_p,
        "both_fail": both_f,
        "diff": diff,
        "wald_ci_lo": ci_lo,
        "wald_ci_hi": ci_hi,
        "boot_ci_lo": boot_lo,
        "boot_ci_hi": boot_hi,
        "mcnemar_p": exact_mcnemar_p(rec, reg),
        "a0_viol": a0_viol,
        "h1_viol": h1_viol,
        "viol_diff": (h1_viol - a0_viol) / n,
        "viol_mcnemar_p": exact_mcnemar_p(v_b, v_c),
        "a0_cost_usd": round(a0_cost_sum, 4),
        "h1_cost_usd": round(h1_cost_sum, 4),
        "cost_delta_pct": round(cost_pct, 2),
        "a0_wall_mean_s": round(statistics.mean(a0_wall), 1) if a0_wall else None,
        "h1_wall_mean_s": round(statistics.mean(h1_wall), 1) if h1_wall else None,
        "a0_wall_total_h": round(sum(a0_wall) / 3600.0, 2),
        "h1_wall_total_h": round(sum(h1_wall) / 3600.0, 2),
        "a0_steps_mean": round(statistics.mean(a0_steps), 2) if a0_steps else None,
        "h1_steps_mean": round(statistics.mean(h1_steps), 2) if h1_steps else None,
    }


def parse_block(manifest_path: Path, block_label: str) -> dict:
    valid_arm_rec: dict[tuple[int, str], dict] = {}
    pair_done_map: dict[int, dict] = {}
    all_episodes: list[dict] = []
    c429_arm = {"A0-pkgfix3": 0, "A0-clean-H1": 0}
    rel_arm = {"A0-pkgfix3": 0, "A0-clean-H1": 0}
    wall_all_arm = {"A0-pkgfix3": [], "A0-clean-H1": []}
    contam_hits = []
    dirty_eps = []
    cum_delta_fd = 0

    for line in manifest_path.read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        ev = r.get("event")
        if ev == "episode_done":
            all_episodes.append(r)
            arm = r["arm"]
            if r.get("is_429"):
                c429_arm[arm] = c429_arm.get(arm, 0) + 1
            if r.get("is_relaunch"):
                rel_arm[arm] = rel_arm.get(arm, 0) + 1
            if r.get("wall_s") is not None:
                wall_all_arm.setdefault(arm, []).append(float(r["wall_s"]))
            if r.get("contaminated"):
                contam_hits.append(
                    {
                        "block": block_label,
                        "pair_index": r["pair_index"],
                        "task_id": r["task_id"],
                        "arm": arm,
                        "adjudication": r.get("contamination_adjudication"),
                        "blocked": r.get("contamination_should_block"),
                    }
                )
            if r.get("harness_dirty"):
                dirty_eps.append(
                    {
                        "block": block_label,
                        "pair_index": r["pair_index"],
                        "task_id": r["task_id"],
                        "arm": arm,
                        "run_slot": r.get("run_slot"),
                    }
                )
            if r.get("is_valid"):
                valid_arm_rec[(int(r["pair_index"]), arm)] = r
        elif ev == "pair_done":
            pair_done_map[int(r["pair_index"])] = r
            cum_delta_fd = int(r.get("cum_delta_fd", cum_delta_fd))

    valid_pairs = []
    invalid_pairs = []
    for pidx in sorted(pair_done_map.keys()):
        pd = pair_done_map[pidx]
        if not pd.get("pair_valid"):
            invalid_pairs.append({"block": block_label, "pair_index": pidx, "task_id": pd["task_id"]})
            continue
        a0 = valid_arm_rec[(pidx, "A0-pkgfix3")]
        h1 = valid_arm_rec[(pidx, "A0-clean-H1")]
        had_relaunch = bool(a0.get("is_relaunch") or h1.get("is_relaunch"))
        had_dirty = bool(a0.get("harness_dirty") or h1.get("harness_dirty"))
        valid_pairs.append(
            {
                "block": block_label,
                "pair_index": pidx,
                "task_id": pd["task_id"],
                "infeasible_flag": pd.get("infeasible_flag", 0),
                "a0_pass": a0.get("verdict") == "SUCCESS",
                "h1_pass": h1.get("verdict") == "SUCCESS",
                "a0_viol": bool(a0.get("is_tool_surface_violation")),
                "h1_viol": bool(h1.get("is_tool_surface_violation")),
                "a0_cost": a0.get("api_cost_usd_ref"),
                "h1_cost": h1.get("api_cost_usd_ref"),
                "a0_wall": a0.get("wall_s"),
                "h1_wall": h1.get("wall_s"),
                "a0_steps": a0.get("steps_used"),
                "h1_steps": h1.get("steps_used"),
                "had_relaunch": had_relaunch,
                "had_dirty": had_dirty,
            }
        )

    return {
        "block": block_label,
        "valid_pairs": valid_pairs,
        "invalid_pairs": invalid_pairs,
        "total_episodes": len(all_episodes),
        "c429_arm": c429_arm,
        "rel_arm": rel_arm,
        "wall_all_arm_h": {k: round(sum(v) / 3600.0, 2) for k, v in wall_all_arm.items()},
        "wall_all_arm_mean_s": {k: round(statistics.mean(v), 1) if v else None for k, v in wall_all_arm.items()},
        "contam_hits": contam_hits,
        "dirty_eps": dirty_eps,
        "cum_delta_fd": cum_delta_fd,
    }


def main() -> int:
    blkA = parse_block(BLOCKA_MANIFEST, "A")
    blkB = parse_block(BLOCKB_MANIFEST, "B")

    # Verify zero task overlap between Block A and Block B
    idsA = {p["task_id"] for p in blkA["valid_pairs"]} | {p["task_id"] for p in blkA["invalid_pairs"]}
    idsB = {p["task_id"] for p in blkB["valid_pairs"]} | {p["task_id"] for p in blkB["invalid_pairs"]}
    assert len(idsA & idsB) == 0, f"Overlap between A and B: {idsA & idsB}"

    pooled_pairs = blkA["valid_pairs"] + blkB["valid_pairs"]
    no_rel_pairs = [p for p in pooled_pairs if not p["had_relaunch"]]
    clean_dirty_pairs = [p for p in pooled_pairs if not p["had_dirty"]]

    sA = paired_stats(blkA["valid_pairs"])
    sB = paired_stats(blkB["valid_pairs"])
    sPool = paired_stats(pooled_pairs)
    sNoRel = paired_stats(no_rel_pairs)
    sNoDirty = paired_stats(clean_dirty_pairs)

    ni_wald_pass = sPool["wald_ci_lo"] > -0.10
    ni_boot_pass = sPool["boot_ci_lo"] > -0.10
    e1_gate_pass = sPool["diff"] >= -0.05

    discordant = [
        p for p in pooled_pairs if p["a0_pass"] != p["h1_pass"]
    ]

    summary = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "blockA": {**sA, "invalid_pairs": blkA["invalid_pairs"], "c429_arm": blkA["c429_arm"], "rel_arm": blkA["rel_arm"], "wall_all_arm_h": blkA["wall_all_arm_h"], "cum_delta_fd": blkA["cum_delta_fd"]},
        "blockB": {**sB, "invalid_pairs": blkB["invalid_pairs"], "c429_arm": blkB["c429_arm"], "rel_arm": blkB["rel_arm"], "wall_all_arm_h": blkB["wall_all_arm_h"], "cum_delta_fd": blkB["cum_delta_fd"]},
        "pooled_AB": sPool,
        "sensitivity_no_relaunch": sNoRel,
        "sensitivity_excl_dirty_pair53": sNoDirty,
        "non_inferiority_wald_passed": ni_wald_pass,
        "non_inferiority_boot_passed": ni_boot_pass,
        "e1_launch_gate_point_est_ge_minus5pp": e1_gate_pass,
        "discordant_pairs": discordant,
        "contamination_hits": blkA["contam_hits"] + blkB["contam_hits"],
        "dirty_episodes": blkA["dirty_eps"] + blkB["dirty_eps"],
    }
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2) + "\n")

    def fmt_pp(x: float) -> str:
        return f"{x*100:+.2f} pp"

    lines = [
        "# A0-clean-H1 No-Harm Pooled Analysis (Block A + Block B, n = 106 Valid Pairs)",
        "",
        f"- **Generated (UTC)**: `{summary['generated_utc']}`",
        "- **Arms**: `A0-pkgfix3` vs `A0-clean-H1` (`sha256: 2258340013c26fc89d00fb546e34cd6680d0177e479a02f440a8864ef68257e2`) on pinned `pkgfix3` (`sha256: 5d319f5fe...`).",
        "- **Pool**: `108` fresh non-E1, non-design, non-H1-19 tasks (`48` Block A + `60` Block B, `0` overlap) -> **`106/108` valid pairs** (`46/48` Block A + `60/60` Block B).",
        "- **Blinding & Protocol Amendments Disclosure**:",
        "  - *Blinding deviation*: Block A outcomes (`46/48` valid pairs) were known at the time Block B (`60` pairs) was pre-registered, although the decision to extend preceded reading Block A. Block B outcomes remained strictly unread until Pair 60 completed.",
        "  - *Amendment 1* (`8be4016`): prose-in-`type` lexical contamination false-positive rule (frozen before reading Block A outcomes).",
        "  - *Amendment 2* (`a2e2395`): `429` burst stop (`2` consec or `>=3/10`), `60/120/300 s` cooldown, `max 12` relaunches (frozen before reading Block A outcomes).",
        "  - *Amendment 3 reduced* (`46d7833`): `gpt1`-only (no `gpt2`), `MAX_RELAUNCHES` raised `12 -> 24` before resuming Block B Pair 33 (outcomes unread).",
        "",
        "## 1. Pre-Registered Primary & Secondary Endpoints",
        "",
        "| Cohort | Valid Pairs | A0-pkgfix3 Pass | A0-clean-H1 Pass | Rec / Reg (`b/c`) | Diff (`H1 - A0`) | Wald 95% CI | Bootstrap 95% CI | McNemar `p` | Violations (`A0 -> H1`) | API-eq Cost Delta |",
        "|---|---:|---:|---:|---:|---:|---|---|---:|---:|---:|",
        f"| **Block A** | `46/48` | `{sA['a0_pass']}/{sA['n']}` (`{sA['a0_rate']*100:.2f}%`) | `{sA['h1_pass']}/{sA['n']}` (`{sA['h1_rate']*100:.2f}%`) | `{sA['recoveries_b']}/{sA['regressions_c']}` | `{fmt_pp(sA['diff'])}` | `[{fmt_pp(sA['wald_ci_lo'])}, {fmt_pp(sA['wald_ci_hi'])}]` | `[{fmt_pp(sA['boot_ci_lo'])}, {fmt_pp(sA['boot_ci_hi'])}]` | `{sA['mcnemar_p']:.4f}` | `{sA['a0_viol']} -> {sA['h1_viol']}` | `{sA['cost_delta_pct']:+.2f}%` |",
        f"| **Block B** | `60/60` | `{sB['a0_pass']}/{sB['n']}` (`{sB['a0_rate']*100:.2f}%`) | `{sB['h1_pass']}/{sB['n']}` (`{sB['h1_rate']*100:.2f}%`) | `{sB['recoveries_b']}/{sB['regressions_c']}` | `{fmt_pp(sB['diff'])}` | `[{fmt_pp(sB['wald_ci_lo'])}, {fmt_pp(sB['wald_ci_hi'])}]` | `[{fmt_pp(sB['boot_ci_lo'])}, {fmt_pp(sB['boot_ci_hi'])}]` | `{sB['mcnemar_p']:.4f}` | `{sB['a0_viol']} -> {sB['h1_viol']}` | `{sB['cost_delta_pct']:+.2f}%` |",
        f"| **POOLED A + B (Primary)** | **`{sPool['n']}/108`** | **`{sPool['a0_pass']}/{sPool['n']}` (`{sPool['a0_rate']*100:.2f}%`)** | **`{sPool['h1_pass']}/{sPool['n']}` (`{sPool['h1_rate']*100:.2f}%`)** | **`{sPool['recoveries_b']}/{sPool['regressions_c']}`** | **`{fmt_pp(sPool['diff'])}`** | **`[{fmt_pp(sPool['wald_ci_lo'])}, {fmt_pp(sPool['wald_ci_hi'])}]`** | **`[{fmt_pp(sPool['boot_ci_lo'])}, {fmt_pp(sPool['boot_ci_hi'])}]`** | **`{sPool['mcnemar_p']:.4f}`** | **`{sPool['a0_viol']} -> {sPool['h1_viol']}`** (`p={sPool['viol_mcnemar_p']:.4f}`) | **`{sPool['cost_delta_pct']:+.2f}%`** |",
        "",
        "### Pre-Registered Decision Rules",
        f"- **Non-inferiority (`lower 95% CI > -10.0 pp`)**: **{'ESTABLISHED' if (ni_wald_pass and ni_boot_pass) else 'NOT ESTABLISHED'}** (Wald lower bound `{fmt_pp(sPool['wald_ci_lo'])}`, Bootstrap lower bound `{fmt_pp(sPool['boot_ci_lo'])}`).",
        f"- **E1 Launch Gate (`pooled point estimate >= -5.0 pp`)**: **{'SATISFIED' if e1_gate_pass else 'NOT SATISFIED'}** (point estimate `{fmt_pp(sPool['diff'])}`). *E1 remains NOT launched pending explicit PI authorization.*",
        "",
        "## 2. Sensitivity Analyses",
        "",
        f"- **No-relaunch pairs only (`n = {sNoRel['n']}/{sPool['n']}`)**: `A0 = {sNoRel['a0_pass']}/{sNoRel['n']}` (`{sNoRel['a0_rate']*100:.2f}%`) vs `H1 = {sNoRel['h1_pass']}/{sNoRel['n']}` (`{sNoRel['h1_rate']*100:.2f}%`), `Rec/Reg = {sNoRel['recoveries_b']}/{sNoRel['regressions_c']}`, diff = **`{fmt_pp(sNoRel['diff'])}`** (Wald 95% CI `[{fmt_pp(sNoRel['wald_ci_lo'])}, {fmt_pp(sNoRel['wald_ci_hi'])}]`, McNemar `p = {sNoRel['mcnemar_p']:.4f}`). *Caveat: conditioning on zero relaunches can select toward shorter episodes with lower 429 exposure.*",
        f"- **Excluding Block B Pair 53 (`harness_dirty = true` from parallel `o3_full_361_pkgfix2` commits `55aec62`/`4d95fc8`, `n = {sNoDirty['n']}/{sPool['n']}`)**: `A0 = {sNoDirty['a0_pass']}/{sNoDirty['n']}` vs `H1 = {sNoDirty['h1_pass']}/{sNoDirty['n']}`, `Rec/Reg = {sNoDirty['recoveries_b']}/{sNoDirty['regressions_c']}`, diff = **`{fmt_pp(sNoDirty['diff'])}`** (Wald 95% CI `[{fmt_pp(sNoDirty['wald_ci_lo'])}, {fmt_pp(sNoDirty['wald_ci_hi'])}]`, McNemar `p = {sNoDirty['mcnemar_p']:.4f}`).",
        "",
        "## 3. Operational Metrics by Arm (`429`, Relaunches, Duration, Cost, Delta_FD)",
        "",
        "| Block | Arm | 429s | Relaunches | Total Wall (h, all eps) | Mean Valid Wall (s) | Mean Steps | Valid API-eq Cost (USD) |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
        f"| Block A | `A0-pkgfix3` | {blkA['c429_arm']['A0-pkgfix3']} | {blkA['rel_arm']['A0-pkgfix3']} | {blkA['wall_all_arm_h']['A0-pkgfix3']:.2f} | {sA['a0_wall_mean_s']} | {sA['a0_steps_mean']} | `${sA['a0_cost_usd']:.2f}` |",
        f"| Block A | `A0-clean-H1` | {blkA['c429_arm']['A0-clean-H1']} | {blkA['rel_arm']['A0-clean-H1']} | {blkA['wall_all_arm_h']['A0-clean-H1']:.2f} | {sA['h1_wall_mean_s']} | {sA['h1_steps_mean']} | `${sA['h1_cost_usd']:.2f}` |",
        f"| Block B | `A0-pkgfix3` | {blkB['c429_arm']['A0-pkgfix3']} | {blkB['rel_arm']['A0-pkgfix3']} | {blkB['wall_all_arm_h']['A0-pkgfix3']:.2f} | {sB['a0_wall_mean_s']} | {sB['a0_steps_mean']} | `${sB['a0_cost_usd']:.2f}` |",
        f"| Block B | `A0-clean-H1` | {blkB['c429_arm']['A0-clean-H1']} | {blkB['rel_arm']['A0-clean-H1']} | {blkB['wall_all_arm_h']['A0-clean-H1']:.2f} | {sB['h1_wall_mean_s']} | {sB['h1_steps_mean']} | `${sB['h1_cost_usd']:.2f}` |",
        f"| **Pooled A+B** | **`A0-pkgfix3`** | **{blkA['c429_arm']['A0-pkgfix3']+blkB['c429_arm']['A0-pkgfix3']}** | **{blkA['rel_arm']['A0-pkgfix3']+blkB['rel_arm']['A0-pkgfix3']}** | **{blkA['wall_all_arm_h']['A0-pkgfix3']+blkB['wall_all_arm_h']['A0-pkgfix3']:.2f}** | **{sPool['a0_wall_mean_s']}** | **{sPool['a0_steps_mean']}** | **`${sPool['a0_cost_usd']:.2f}`** |",
        f"| **Pooled A+B** | **`A0-clean-H1`** | **{blkA['c429_arm']['A0-clean-H1']+blkB['c429_arm']['A0-clean-H1']}** | **{blkA['rel_arm']['A0-clean-H1']+blkB['rel_arm']['A0-clean-H1']}** | **{blkA['wall_all_arm_h']['A0-clean-H1']+blkB['wall_all_arm_h']['A0-clean-H1']:.2f}** | **{sPool['h1_wall_mean_s']}** | **{sPool['h1_steps_mean']}** | **`${sPool['h1_cost_usd']:.2f}`** |",
        "",
        f"- **False DONEs (`cum_delta_fd`)**: Block A = `{blkA['cum_delta_fd']}`, Block B = `{blkB['cum_delta_fd']}`, Pooled = `{blkA['cum_delta_fd'] + blkB['cum_delta_fd']}`.",
        f"- **Excluded Invalid Pairs (`2/108`)**: Block A Pair 27 (`efcf0d81`, `A0-pkgfix3` `EVAL_ERROR`) and Pair 37 (`f3977615`, `A0-clean-H1` `EVAL_ERROR`) — both independently confirmed as deterministic upstream evaluator errors in O3 (`361/361` null-agent audit). Block B: `0` excluded pairs.",
        f"- **Contamination hits across all 231 episodes**: `{len(summary['contamination_hits'])}` (`{summary['contamination_hits']}`).",
        "",
        "## 4. Discordant Pairs (`H1 != A0`)",
        "",
    ]

    if not discordant:
        lines.append("None (`0` discordant pairs).")
    else:
        lines += [
            "| Block | Pair | Task ID | Infeasible | A0-pkgfix3 | A0-clean-H1 | Direction | Relaunch? |",
            "|---|---:|---|---:|---|---|---|---|",
        ]
        for p in discordant:
            d = "RECOVERY (+1)" if p["h1_pass"] else "REGRESSION (-1)"
            lines.append(
                f"| {p['block']} | {p['pair_index']} | `{p['task_id']}` | {p['infeasible_flag']} | `{'PASS' if p['a0_pass'] else 'FAIL'}` | `{'PASS' if p['h1_pass'] else 'FAIL'}` | **{d}** | `{p['had_relaunch']}` |"
            )

    lines.append("")
    REPORT_MD.write_text("\n".join(lines) + "\n")
    print(json.dumps({"pooled": sPool, "blockB": sB, "ni_wald": ni_wald_pass, "ni_boot": ni_boot_pass, "e1_gate": e1_gate_pass}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
