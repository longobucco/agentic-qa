"""Consistency tests verifying that documentation figures match summary_metrics.json."""

import json
import pathlib
import re

EXP_DIR = pathlib.Path(__file__).resolve().parent
DOCS_DIR = EXP_DIR / "docs"


def test_final_report_figures_match_summary_metrics():
    m = json.loads((DOCS_DIR / "summary_metrics.json").read_text(encoding="utf-8"))
    report = (DOCS_DIR / "FINAL_REPORT.md").read_text(encoding="utf-8")

    # Pilot figures
    assert f"{m['pilot_48']['total_api_cost_usd']:.2f}" in report
    assert "11/12 target" in report

    # General screening figures
    g = m["general_screening_56"]
    assert f"{g['total_api_cost_usd']:.2f}" in report
    assert f"{g['valid_pairs']}/30" in report
    assert f"[{g['zero_discordance_exact_95ci_rate'][0]:.4f}, {g['zero_discordance_exact_95ci_rate'][1]:.4f}]" in report

    # Focused screening figures
    f = m["focused_screening_48"]
    st = f["stratified_79_task_estimate"]
    assert f"{f['total_api_cost_recorded_usd']:.2f}" in report
    assert f"{f['cost_complete_pairs_23']['overhead_pct']:.2f}%" in report
    assert f"{f['cost_posthoc_without_bb83cab4_22']['overhead_pct']:.2f}%" in report
    assert f"{st['reweighted_mean_diff']:+.4f}" in report
    assert f"[{st['reweighted_ci95_t_df9'][0]:+.4f}, {st['reweighted_ci95_t_df9'][1]:+.4f}]" in report
    assert f"[{st['reweighted_ci95_cp_recombined_approx'][0]:+.4f}, {st['reweighted_ci95_cp_recombined_approx'][1]:+.4f}]" in report


def test_docs_have_no_italian_or_unsupported_negative_wording():
    forbidden = ["INCONCLUSIVO", "recuperi", "regressioni", "coppie valide", "negative"]
    for fn in ("FINAL_REPORT.md", "README.md", "PROTOCOLS.md", "PROVENANCE_AI.md"):
        txt = (DOCS_DIR / fn).read_text(encoding="utf-8")
        for word in forbidden:
            assert not re.search(rf"\b{re.escape(word)}\b", txt, re.I), f"Found '{word}' in {fn}"
