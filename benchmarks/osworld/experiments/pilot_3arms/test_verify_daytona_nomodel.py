"""Unit tests proving watchdog interruption, ID-scoped teardown, budget cap, and DOCX builder."""
import time
import zipfile
import io

from benchmarks.osworld.experiments.pilot_3arms.verify_daytona_nomodel import (
    check_budget_cap,
    make_minimal_docx_bytes,
    run_with_watchdog,
)


def test_budget_cap_enforced():
    ok = check_budget_cap(2, 600, 0.25)
    assert ok["within_cap"] is True
    assert ok["worst_case_total_usd"] < 0.15

    too_high = check_budget_cap(2, 3600, 0.25)
    assert too_high["within_cap"] is False


def test_watchdog_interrupts_hanging_work_and_runs_id_scoped_teardown():
    torn_down = []

    def create_fn(on_id):
        on_id("sb-test-001")
        return "fake-ctrl"

    def hanging_work(ctrl, remaining_s):
        time.sleep(10)
        return {"should": "never_finish"}

    def teardown_fn(sb_id):
        torn_down.append(sb_id)
        return {"sandbox_id": sb_id, "still_active_or_billable": False}

    t0 = time.monotonic()
    res = run_with_watchdog(1, create_fn, hanging_work, teardown_fn)
    dt = time.monotonic() - t0

    assert res["timed_out"] is True
    assert dt < 3.0
    assert res["sandbox_ids"] == ["sb-test-001"]
    assert torn_down == ["sb-test-001"]
    assert res["teardown"][0]["still_active_or_billable"] is False


def test_watchdog_teardown_even_when_provision_hangs_after_create():
    torn_down = []

    def hanging_create(on_id):
        on_id("sb-hang-prov")
        time.sleep(10)
        return "never"

    def teardown_fn(sb_id):
        torn_down.append(sb_id)
        return {"sandbox_id": sb_id, "still_active_or_billable": False}

    res = run_with_watchdog(1, hanging_create, lambda c, r: {}, teardown_fn)
    assert res["timed_out"] is True
    assert torn_down == ["sb-hang-prov"]


def test_minimal_docx_contains_initial_text():
    raw = make_minimal_docx_bytes("HELLO_SENTINEL")
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        xml = zf.read("word/document.xml").decode("utf-8")
    assert "HELLO_SENTINEL" in xml
