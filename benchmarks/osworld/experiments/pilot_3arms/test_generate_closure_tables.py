"""Unit tests for generate_closure_tables.py."""

from benchmarks.osworld.experiments.pilot_3arms.generate_closure_tables import (
    clopper_pearson_ci,
    exact_mcnemar_p,
    summarize_focused_screening,
    summarize_general_screening,
    summarize_pilot,
)


def test_pilot_reconciliation():
    p = summarize_pilot()
    assert p["attempts"] == 48
    assert p["valid_episodes"] == 47
    assert p["invalid_episodes"] == 1
    assert p["paired_target"]["Spec-Anchor"] == {
        "recovery": 3,
        "both_pass": 2,
        "both_fail": 6,
        "uncomparable": 1,
    }
    assert p["paired_target"]["RO-ACI"] == {
        "recovery": 3,
        "regression": 2,
        "both_fail": 6,
        "uncomparable": 1,
    }


def test_general_screening_reconciliation():
    g = summarize_general_screening()
    assert g["executed_attempts"] == 56
    assert g["unlaunched_attempts"] == 4
    assert g["valid_pairs"] == 21
    assert g["paired"].get("recovery", 0) == 0
    assert g["paired"].get("regression", 0) == 0
    assert g["decision"] == "INCONCLUSIVE_INSUFFICIENT_COVERAGE"
    assert g["zero_discordance_exact_95ci_rate"] == [0.0, 0.1611]
    assert g["sensitivity_if_4_tool_surface_violations_counted_as_valid_failure"]["valid_pairs_total"] == 24


def test_focused_screening_reconciliation_and_costs():
    f = summarize_focused_screening()
    assert f["attempts"] == 48
    assert f["valid_pairs"] == 24
    assert f["paired"] == {"recovery": 4, "regression": 5, "both_pass": 8, "both_fail": 7}
    assert f["net_count"] == -1
    assert f["population_reconciliation"]["post_general_population_269"] == 269
    assert f["population_reconciliation"]["margin_subpopulation_79"] == 79
    assert f["stratified_79_task_estimate"]["reweighted_mean_diff"] == 0.1266
    assert len(f["cost_complete_pairs_23"]["excluded_missing_cost"]) == 1
    assert f["cost_complete_pairs_23"]["overhead_pct"] == 45.66
    assert f["cost_posthoc_without_bb83cab4_22"]["overhead_pct"] == 9.66
    assert f["decision"] == "STOP"


def test_stats_helpers():
    assert exact_mcnemar_p(4, 5) == 1.0
    lo, hi = clopper_pearson_ci(4, 9)
    assert 0.13 < lo < 0.14
    assert 0.78 < hi < 0.79
