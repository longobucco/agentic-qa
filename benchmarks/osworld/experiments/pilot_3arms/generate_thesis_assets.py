#!/usr/bin/env python3
"""Generate CSV/LaTeX tables and publication figures for the thesis from summary_metrics.json."""

from __future__ import annotations

import csv
import json
import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EXP_DIR = pathlib.Path(__file__).resolve().parent
DOCS_DIR = EXP_DIR / "docs"
ASSETS_DIR = DOCS_DIR / "thesis_assets"


def write_csv_and_tex(name: str, headers: list[str], rows: list[list[str]], caption: str, label: str) -> None:
    csv_path = ASSETS_DIR / f"{name}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)

    col_spec = "l" + "c" * (len(headers) - 1)
    tex_lines = [
        "\\begin{table}[ht]",
        "\\centering",
        f"\\caption{{{caption}}}",
        f"\\label{{{label}}}",
        f"\\begin{{tabular}}{{{col_spec}}}",
        "\\hline",
        " & ".join(headers) + " \\\\",
        "\\hline",
    ]
    for r in rows:
        escaped = [str(c).replace("_", "\\_").replace("%", "\\%").replace("$", "\\$") for c in r]
        tex_lines.append(" & ".join(escaped) + " \\\\")
    tex_lines.extend(["\\hline", "\\end{tabular}", "\\end{table}", ""])
    (ASSETS_DIR / f"{name}.tex").write_text("\n".join(tex_lines), encoding="utf-8")


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    m = json.loads((DOCS_DIR / "summary_metrics.json").read_text(encoding="utf-8"))
    p = m["pilot_48"]
    g = m["general_screening_56"]
    f = m["focused_screening_48"]

    # 1. Summary table of phases
    write_csv_and_tex(
        "phases_summary",
        ["Phase", "Attempts (Valid)", "Valid Pairs", "Recoveries", "Regressions", "Recorded API Cost (USD)", "Decision"],
        [
            ["Smoke (3 arms)", "3 (3)", "N/A", "N/A", "N/A", "2.34", "Technical OK"],
            ["Pilot: Spec-Anchor vs A0", f"{p['attempts']} ({p['valid_episodes']})", "11/12 target", "3", "0", f"{p['total_api_cost_usd']:.2f}", "EXTEND_TO_SCREENING"],
            ["Pilot: RO-ACI vs A0", f"{p['attempts']} ({p['valid_episodes']})", "11/12 target", "3", "2", f"{p['total_api_cost_usd']:.2f}", "STOP"],
            ["General Screening", f"{g['executed_attempts']} ({g['valid_episodes']})", f"{g['valid_pairs']}/30", "0", "0", f"{g['total_api_cost_usd']:.2f}", "INCONCLUSIVE"],
            ["Focused Screening", f"{f['attempts']} ({f['valid_episodes']})", f"{f['valid_pairs']}/24", "4", "5", f"{f['total_api_cost_recorded_usd']:.2f}", "STOP"],
        ],
        "Summary of experimental phases on OSWorld-Verified (pkgfix3).",
        "tab:phases_summary",
    )

    # 2. Paired outcomes table
    ps = p["paired_target"]["Spec-Anchor"]
    pr = p["paired_target"]["RO-ACI"]
    gp = g["paired"]
    fp = f["paired"]
    write_csv_and_tex(
        "paired_outcomes",
        ["Comparison", "Valid Pairs", "Recoveries", "Regressions", "Both Pass", "Both Fail", "Uncomparable"],
        [
            ["Pilot: Spec-Anchor vs A0", "11", str(ps["recovery"]), "0", str(ps["both_pass"]), str(ps["both_fail"]), str(ps["uncomparable"])],
            ["Pilot: RO-ACI vs A0", "11", str(pr["recovery"]), str(pr["regression"]), "0", str(pr["both_fail"]), str(pr["uncomparable"])],
            ["General Screening: Spec vs A0", str(g["valid_pairs"]), "0", "0", str(gp["both_pass"]), str(gp["both_fail"]), str(gp["uncomparable"])],
            ["Focused Screening: Spec vs A0", str(f["valid_pairs"]), str(fp["recovery"]), str(fp["regression"]), str(fp["both_pass"]), str(fp["both_fail"]), "0"],
        ],
        "Paired outcomes across experimental phases (valid comparable pairs).",
        "tab:paired_outcomes",
    )

    # 3. Costs table (excluding missing-cost pairs)
    fc23 = f["cost_complete_pairs_23"]
    fc22 = f["cost_posthoc_without_bb83cab4_22"]
    write_csv_and_tex(
        "costs_summary",
        ["Scope", "Complete-Cost Pairs (n)", "A0-pkgfix3 (USD)", "Spec-Anchor (USD)", "Overhead (%)"],
        [
            ["Pilot target pairs", "11", "23.9016", "29.1279", "+21.87%"],
            ["General Screening", "21", f"{g['comparable_api_cost_a0_usd']:.4f}", f"{g['comparable_api_cost_spec_usd']:.4f}", f"{g['comparable_overhead_pct']:+.2f}%"],
            ["Focused Screening (excl. 36037439)", "23", f"{fc23['a0_usd']:.4f}", f"{fc23['spec_usd']:.4f}", f"{fc23['overhead_pct']:+.2f}%"],
            ["Focused post-hoc (excl. bb83cab4)", "22", f"{fc22['a0_usd']:.4f}", f"{fc22['spec_usd']:.4f}", f"{fc22['overhead_pct']:+.2f}%"],
        ],
        "Comparable API-equivalent costs across phases (missing-cost pairs excluded).",
        "tab:costs_summary",
    )

    # 4. Figure 1: Paired outcomes by phase (colorblind-safe + hatching)
    labels = ["Pilot Spec\n(n=11)", "Pilot RO-ACI\n(n=11)", "General Scr.\n(n=21)", "Focused Scr.\n(n=24)"]
    recs = [ps["recovery"], pr["recovery"], 0, fp["recovery"]]
    regs = [0, pr["regression"], 0, fp["regression"]]
    bpass = [ps["both_pass"], 0, gp["both_pass"], fp["both_pass"]]
    bfail = [ps["both_fail"], pr["both_fail"], gp["both_fail"], fp["both_fail"]]

    x = list(range(len(labels)))
    w = 0.2
    fig, ax = plt.subplots(figsize=(8.5, 4.5), dpi=150)
    b1 = ax.bar([i - 1.5 * w for i in x], recs, w, label="Recovery (A0 FAIL -> Cand PASS)", color="#009E73", hatch="//", edgecolor="black")
    b2 = ax.bar([i - 0.5 * w for i in x], regs, w, label="Regression (A0 PASS -> Cand FAIL)", color="#D55E00", hatch="\\\\", edgecolor="black")
    b3 = ax.bar([i + 0.5 * w for i in x], bpass, w, label="Both PASS", color="#56B4E9", hatch="..", edgecolor="black")
    b4 = ax.bar([i + 1.5 * w for i in x], bfail, w, label="Both FAIL", color="#999999", hatch="xx", edgecolor="black")
    for bars in (b1, b2, b3, b4):
        for bar in bars:
            h = bar.get_height()
            if h > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, h + 0.25, str(int(h)), ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Number of valid pairs")
    ax.set_title("Paired Outcomes by Experimental Phase (Valid Pairs Denominator Shown)")
    ax.set_ylim(0, 20)
    ax.legend(frameon=True, fontsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(ASSETS_DIR / "fig_paired_outcomes.png")
    plt.close(fig)

    # 5. Figure 2: Focused screening stratified & reweighted intervals (N=79)
    st = f["stratified_79_task_estimate"]
    mx = st["by_stratum"]["mixed"]
    pf = st["by_stratum"]["persistent_fail"]
    y_labels = [
        "Mixed stratum\n(N=14, n=14 census)",
        "Persistent-fail (t-CI)\n(N=65, n=10)",
        "Persistent-fail (CP approx)\n(N=65, n=10)",
        "Reweighted 79-task (t-CI)\n(N=79, n=24)",
        "Reweighted 79-task (CP approx)\n(N=79, n=24)",
    ]
    means = [mx["mean_diff"], pf["mean_diff"], pf["mean_diff"], st["reweighted_mean_diff"], st["reweighted_mean_diff"]]
    lows = [mx["mean_diff"], pf["ci95_t"][0], pf["clopper_pearson_recombined_net_ci_approx"][0], st["reweighted_ci95_t_df9"][0], st["reweighted_ci95_cp_recombined_approx"][0]]
    highs = [mx["mean_diff"], pf["ci95_t"][1], pf["clopper_pearson_recombined_net_ci_approx"][1], st["reweighted_ci95_t_df9"][1], st["reweighted_ci95_cp_recombined_approx"][1]]
    markers = ["s", "o", "D", "^", "v"]
    colors = ["#0072B2", "#E69F00", "#D55E00", "#009E73", "#CC79A7"]

    fig, ax = plt.subplots(figsize=(8.5, 4.5), dpi=150)
    ax.axvline(0.0, color="black", linestyle="--", linewidth=1.0)
    for i in range(len(y_labels)):
        ax.errorbar(
            means[i], i,
            xerr=[[means[i] - lows[i]], [highs[i] - means[i]]],
            fmt=markers[i], color=colors[i], capsize=5, markersize=7, linewidth=2,
        )
        ax.text(highs[i] + 0.02, i, f"{means[i]:+.3f} [{lows[i]:+.3f}, {highs[i]:+.3f}]", va="center", fontsize=8)
    ax.set_yticks(range(len(y_labels)))
    ax.set_yticklabels(y_labels)
    ax.set_xlabel("Paired Success-Rate Difference (Spec-Anchor minus A0-pkgfix3)")
    ax.set_title("Focused Screening: Stratum & Reweighted Estimates on N=79 Margin Population")
    ax.set_xlim(-0.40, 0.92)
    ax.grid(axis="x", linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(ASSETS_DIR / "fig_focused_reweighted.png")
    plt.close(fig)
    print("THESIS_ASSETS_GENERATED:", sorted(p.name for p in ASSETS_DIR.iterdir()))


if __name__ == "__main__":
    main()
