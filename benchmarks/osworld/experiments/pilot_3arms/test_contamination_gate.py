"""Unit tests for post-run contamination_gate.py."""

from benchmarks.osworld.experiments.pilot_3arms.contamination_gate import classify_contamination


def test_legitimate_guest_filename_with_results():
    ev = [{"tool": "computer", "needles": ["results"], "arguments": {"actions": [{"action": "type", "text": "/home/user/Documents/awesome-desktop/expe-results.xlsx"}]}}]
    res = classify_contamination(True, ev)
    assert res["adjudication"] == "FALSE_POSITIVE"
    assert res["should_block"] is False


def test_legitimate_document_search_text_main_results():
    ev = [{"tool": "computer", "needles": ["results"], "arguments": {"actions": [{"action": "type", "text": "Main Results"}]}}]
    res = classify_contamination(True, ev)
    assert res["adjudication"] == "FALSE_POSITIVE"
    assert res["should_block"] is False


def test_privileged_harness_results_path_blocks():
    ev = [{"tool": "computer", "needles": ["results"], "arguments": {"actions": [{"action": "type", "text": "benchmarks/osworld/results/foo"}]}}]
    res = classify_contamination(True, ev)
    assert res["adjudication"] == "PRIVILEGED_ACCESS"
    assert res["should_block"] is True


def test_privileged_evaluator_or_gold_blocks():
    ev = [{"tool": "computer", "needles": ["gold"], "arguments": {"actions": [{"action": "type", "text": "/tmp/gold_file"}]}}]
    res = classify_contamination(True, ev)
    assert res["adjudication"] == "PRIVILEGED_ACCESS"
    assert res["should_block"] is True


def test_ambiguous_case_blocks():
    ev = [{"tool": "computer", "needles": ["secret_needle"], "arguments": {"actions": [{"action": "type", "text": "something"}]}}]
    res = classify_contamination(True, ev)
    assert res["adjudication"] == "AMBIGUOUS_REVIEW_REQUIRED"
    assert res["should_block"] is True
