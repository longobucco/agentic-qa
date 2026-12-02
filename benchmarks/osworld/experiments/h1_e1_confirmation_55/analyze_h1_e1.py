#!/usr/bin/env python3
"""
Separate Confirmatory Analysis Script for E1 (55 tasks, A0-pkgfix3 vs A0-clean-H1).

DO NOT RUN BEFORE PAIR 55 COMPLETES.
Generates a separate E1 report (H1_E1_CONFIRMATION_REPORT.md + h1_e1_summary.json)
without pooling with Block A+B (primary non-inferiority remains pooled A+B).
Includes:
  - Primary paired pass-rate diff (H1 - A0), Wald 95% CI, Bootstrap 95% CI (10k), exact McNemar p.
  - Sensitivity WITH and WITHOUT Pair 28 (batched-type "Confederate gold" FP).
  - Sensitivity on no-relaunch pairs only (with short-episode selection caveat).
  - Secondary endpoints: tool-surface violation rate, API-eq cost delta, Delta_FD.
  - Per-arm 429s, relaunches, duration, steps, and complete lexical-hit log.
"""
from __future__ import annotations

import json
import math
import random
import statistics
from datetime import datetime, timezone
from pathlib import Path

WORKTREE_E1_MANIFEST = Path(
    "/Users/lucavisconti/Thesis/agentic-qa-e1-wt/benchmarks/osworld/experiments/h1_e1_confirmation_55/h1_e1_manifest.jsonl"
)
MAIN_E1_DIR = Path(__file__).resolve().parent
LOCAL_E1_MANIFEST = MAIN_E1_DIR / "h1_e1_manifest.jsonl"
REPORT_MD = MAIN_E1_DIR / "H1_E1_CONFIRMATION_REPORT.md"
SUMMARY_JSON = MAIN_E1_DIR / "h1_e1_summary.json"


def exact_mcnemar_p(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, sum(math.comb(n, i) * (0.5 ** n) for i in range(0, k + 1)) * 2.0)


def paired_stats(pairs: list[dict], seed: int = 20261202) -> dict:
    n = len(pairs)
    if n == 0:
        return {"n": 0}
    a0_p = sum(1 for p in pairs if p["a0_pass"])
    h1_p = sum(1 for p in pairs if p["h1_pass"])
    rec = sum(1 for p in pairs if (not p["a0_pass"]) and p["h1_pass"])
    reg = sum(1 for p in pairs if p["a0_pass"] and (not p["h1_pass"]))
    diffs = [(1 if p["h1_pass"] else 0) - (1 if p["a0_pass"] else 0) for p in pairs]
    diff = (h1_p - a0_p) / n
    var_num = (rec + reg) - ((rec - reg) ** 2) / n
    se = math.sqrt(max(0.0, var_num)) / n
    ci_lo = diff - 1.959963984540054 * se
    ci_hi = diff + 1.959963984540054 * se
    rng = random.Random(seed)
    boots = sorted(sum(rng.choices(diffs, k=n)) / n for _ in range(10000))
    a0_v = sum(1 for p in pairs if p["a0_viol"])
    h1_v = sum(1 for p in pairs if p["h1_viol"])
    vb = sum(1 for p in pairs if (not p["a0_viol"]) and p["h1_viol"])
    vc = sum(1 for p in pairs if p["a0_viol"] and (not p["h1_viol"]))
    a0_c = sum(p["a0_cost"] for p in pairs if p["a0_cost"] is not None)
    h1_c = sum(p["h1_cost"] for p in pairs if p["h1_cost"] is not None)
    c_pct = ((h1_c - a0_c) / a0_c * 100.0) if a0_c > 0 else 0.0
    a0_w = [p["a0_wall"] for p in pairs if p["a0_wall"] is not None]
    h1_w = [p["h1_wall"] for p in pairs if p["h1_wall"] is not None]
    a0_s = [p["a0_steps"] for p in pairs if p["a0_steps"] is not None]
    h1_s = [p["h1_steps"] for p in pairs if p["h1_steps"] is not None]
    return {
        "n": n,
        "a0_pass": a0_p,
        "h1_pass": h1_p,
        "a0_rate": a0_p / n,
        "h1_rate": h1_p / n,
        "recoveries_b": rec,
        "regressions_c": reg,
        "diff": diff,
        "wald_ci_lo": ci_lo,
        "wald_ci_hi": ci_hi,
        "boot_ci_lo": boots[250],
        "boot_ci_hi": boots[9750],
        "mcnemar_p": exact_mcnemar_p(rec, reg),
        "a0_viol": a0_v,
        "h1_viol": h1_v,
        "viol_mcnemar_p": exact_mcnemar_p(vb, vc),
        "a0_cost_usd": round(a0_c, 4),
        "h1_cost_usd": round(h1_c, 4),
        "cost_delta_pct": round(c_pct, 2),
        "a0_wall_mean_s": round(statistics.mean(a0_w), 1) if a0_w else None,
        "h1_wall_mean_s": round(statistics.mean(h1_w), 1) if h1_w else None,
        "a0_steps_mean": round(statistics.mean(a0_s), 2) if a0_s else None,
        "h1_steps_mean": round(statistics.mean(h1_s), 2) if h1_s else None,
    }


def main() -> int:
    mpath = LOCAL_E1_MANIFEST if LOCAL_E1_MANIFEST.exists() else WORKTREE_E1_MANIFEST
    valid_arm: dict[tuple[int, str], dict] = {}
    pair_done: dict[int, dict] = {}
    c429 = {"A0-pkgfix3": 0, "A0-clean-H1": 0}
    rel = {"A0-pkgfix3": 0, "A0-clean-H1": 0}
    wall_all = {"A0-pkgfix3": [], "A0-clean-H1": []}
    dirty_cnt = 0
    contam_hits = []
    cum_dfd = 0
    eps_total = 0

    for line in mpath.read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        ev = r.get("event")
        if ev == "episode_done":
            eps_total += 1
            arm = r["arm"]
            if r.get("is_429"):
                c429[arm] = c429.get(arm, 0) + 1
            if r.get("is_relaunch"):
                rel[arm] = rel.get(arm, 0) + 1
            if r.get("wall_s") is not None:
                wall_all.setdefault(arm, []).append(float(r["wall_s"]))
            if r.get("harness_dirty"):
                dirty_cnt += 1
            if r.get("contaminated"):
                contam_hits.append(
                    {
                        "pair_index": r["pair_index"],
                        "task_id": r["task_id"],
                        "arm": arm,
                        "adjudication": r.get("contamination_adjudication"),
                    }
                )
            if r.get("is_valid"):
                valid_arm[(int(r["pair_index"]), arm)] = r
        elif ev == "pair_done":
            pair_done[int(r["pair_index"])] = r
            cum_dfd = int(r.get("cum_delta_fd", cum_dfd))

    assert len(pair_done) == 55, f"Refusing to unblind E1 before all 55 pairs finish (currently {len(pair_done)}/55)"

    valid_pairs = []
    invalid_pairs = []
    for pidx in sorted(pair_done.keys()):
        pd = pair_done[pidx]
        if not pd.get("pair_valid"):
            invalid_pairs.append({"pair_index": pidx, "task_id": pd["task_id"]})
            continue
        a0 = valid_arm[(pidx, "A0-pkgfix3")]
        h1 = valid_arm[(pidx, "A0-clean-H1")]
        valid_pairs.append(
            {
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
                "had_relaunch": bool(a0.get("is_relaunch") or h1.get("is_relaunch")),
            }
        )

    s_all = paired_stats(valid_pairs)
    s_no28 = paired_stats([p for p in valid_pairs if p["pair_index"] != 28])
    s_norel = paired_stats([p for p in valid_pairs if not p["had_relaunch"]])
    discordant = [p for p in valid_pairs if p["a0_pass"] != p["h1_pass"]]

    summary = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "e1_with_pair28": s_all,
        "e1_without_pair28": s_no28,
        "e1_no_relaunch": s_norel,
        "invalid_pairs": invalid_pairs,
        "episodes_total": eps_total,
        "harness_dirty_episodes": dirty_cnt,
        "c429_arm": c429,
        "rel_arm": rel,
        "wall_all_arm_h": {k: round(sum(v) / 3600.0, 2) for k, v in wall_all.items()},
        "cum_delta_fd": cum_dfd,
        "contamination_hits": contam_hits,
        "discordant_pairs": discordant,
    }
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2) + "\n")

    def fmt_pp(x: float) -> str:
        return f"{x*100:+.2f} pp"

    lines = [
        "# A0-clean-H1 Confirmatory E1 Report (Separate from Pooled A+B No-Harm)",
        "",
        f"- **Generated (UTC)**: `{summary['generated_utc']}`",
        "- **Scope**: Separate confirmatory evaluation on the `55`-task E1 split (`h1_e1_confirmation_55`, `0f2dd5d` isolated worktree). Primary non-inferiority remains the pooled A+B analysis (`n = 106/108`).",
        f"- **Integrity**: `harness_dirty = {dirty_cnt}/{eps_total}`, `cum_delta_fd = {cum_dfd}`, weekly `gpt1` reset window `2026-12-09 05:45 CET`.",
        "",
        "## 1. Primary & Sensitivity Results (With and Without Pair 28)",
        "",
        "| Cohort | Valid Pairs | A0-pkgfix3 | A0-clean-H1 | Rec/Reg (`b/c`) | Diff (`H1 - A0`) | Wald 95% CI | Bootstrap 95% CI | McNemar `p` | Violations (`A0 -> H1`) | API-eq Cost Delta |",
        "|---|---:|---:|---:|---:|---:|---|---|---:|---:|---:|",
        f"| **E1 Full (incl. Pair 28)** | `{s_all['n']}/55` | `{s_all['a0_pass']}/{s_all['n']}` (`{s_all['a0_rate']*100:.2f}%`) | `{s_all['h1_pass']}/{s_all['n']}` (`{s_all['h1_rate']*100:.2f}%`) | `{s_all['recoveries_b']}/{s_all['regressions_c']}` | **`{fmt_pp(s_all['diff'])}`** | `[{fmt_pp(s_all['wald_ci_lo'])}, {fmt_pp(s_all['wald_ci_hi'])}]` | `[{fmt_pp(s_all['boot_ci_lo'])}, {fmt_pp(s_all['boot_ci_hi'])}]` | `{s_all['mcnemar_p']:.4f}` | `{s_all['a0_viol']} -> {s_all['h1_viol']}` (`p={s_all['viol_mcnemar_p']:.4f}`) | `{s_all['cost_delta_pct']:+.2f}%` |",
        f"| **E1 Excl. Pair 28** | `{s_no28['n']}/54` | `{s_no28['a0_pass']}/{s_no28['n']}` (`{s_no28['a0_rate']*100:.2f}%`) | `{s_no28['h1_pass']}/{s_no28['n']}` (`{s_no28['h1_rate']*100:.2f}%`) | `{s_no28['recoveries_b']}/{s_no28['regressions_c']}` | **`{fmt_pp(s_no28['diff'])}`** | `[{fmt_pp(s_no28['wald_ci_lo'])}, {fmt_pp(s_no28['wald_ci_hi'])}]` | `[{fmt_pp(s_no28['boot_ci_lo'])}, {fmt_pp(s_no28['boot_ci_hi'])}]` | `{s_no28['mcnemar_p']:.4f}` | `{s_no28['a0_viol']} -> {s_no28['h1_viol']}` | `{s_no28['cost_delta_pct']:+.2f}%` |",
        f"| **No-Relaunch Pairs Only** | `{s_norel['n']}/{s_all['n']}` | `{s_norel['a0_pass']}/{s_norel['n']}` (`{s_norel['a0_rate']*100:.2f}%`) | `{s_norel['h1_pass']}/{s_norel['n']}` (`{s_norel['h1_rate']*100:.2f}%`) | `{s_norel['recoveries_b']}/{s_norel['regressions_c']}` | `{fmt_pp(s_norel['diff'])}` | `[{fmt_pp(s_norel['wald_ci_lo'])}, {fmt_pp(s_norel['wald_ci_hi'])}]` | `[{fmt_pp(s_norel['boot_ci_lo'])}, {fmt_pp(s_norel['boot_ci_hi'])}]` | `{s_norel['mcnemar_p']:.4f}` | `{s_norel['a0_viol']} -> {s_norel['h1_viol']}` | `{s_norel['cost_delta_pct']:+.2f}%` |",
        "",
        "*Caveat on no-relaunch sensitivity: excluding relaunched pairs can select toward shorter episodes with lower 429 exposure.*",
        "",
        "## 2. Operational Metrics by Arm",
        "",
        "| Arm | 429s | Relaunches | Total Wall (h, all eps) | Mean Valid Wall (s) | Mean Steps | Valid API-eq Cost (USD) |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| `A0-pkgfix3` | {c429['A0-pkgfix3']} | {rel['A0-pkgfix3']} | {summary['wall_all_arm_h']['A0-pkgfix3']:.2f} | {s_all['a0_wall_mean_s']} | {s_all['a0_steps_mean']} | `${s_all['a0_cost_usd']:.2f}` |",
        f"| `A0-clean-H1` | {c429['A0-clean-H1']} | {rel['A0-clean-H1']} | {summary['wall_all_arm_h']['A0-clean-H1']:.2f} | {s_all['h1_wall_mean_s']} | {s_all['h1_steps_mean']} | `${s_all['h1_cost_usd']:.2f}` |",
        "",
        f"- **Excluded Invalid Pairs**: `{len(invalid_pairs)}` (`{invalid_pairs}`).",
        f"- **Lexical Contamination Hits Logged**: `{len(contam_hits)}` (`{contam_hits}`).",
        "",
        "## 3. Discordant Pairs (`H1 != A0`)",
        "",
    ]
    if not discordant:
        lines.append("None (`0` discordant pairs).")
    else:
        lines += [
            "| Pair | Task ID | Infeasible | A0-pkgfix3 | A0-clean-H1 | Direction | Relaunch? |",
            "|---:|---|---:|---|---|---|---|",
        ]
        for p in discordant:
            d = "RECOVERY (+1)" if p["h1_pass"] else "REGRESSION (-1)"
            lines.append(
                f"| {p['pair_index']} | `{p['task_id']}` | {p['infeasible_flag']} | `{'PASS' if p['a0_pass'] else 'FAIL'}` | `{'PASS' if p['h1_pass'] else 'FAIL'}` | **{d}** | `{p['had_relaunch']}` |"
            )

    lines.append("")
    REPORT_MD.write_text("\n".join(lines) + "\n")
    print(json.dumps({"with_28": s_all, "without_28": s_no28}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
