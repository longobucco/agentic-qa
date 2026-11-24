"""Comprehensive unit tests for A0-pkgfix3, Spec-Anchor, and RO-ACI security/observability."""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

from benchmarks.osworld import arms, config
from benchmarks.osworld.mcp import ro_aci
from benchmarks.osworld.mcp.official_computer import ComputerSession
from benchmarks.osworld.runners import common
from benchmarks.osworld.experiments.pilot_3arms.spec_anchor_audit import parse_spec_anchor_run
from benchmarks.osworld.experiments.pilot_3arms.verify_daytona_nomodel import (
    PKGFIX3_DIGEST,
    make_minimal_docx_bytes,
)


class _LocalSubprocessCtrl:
    """Fake controller that runs `_GUEST_HELPER` locally with custom allowed_roots for testing."""

    def __init__(self, allowed_roots):
        self.allowed_roots = list(allowed_roots)
        self.calls = []

    def run(self, command, *, timeout=120):
        self.calls.append(command)
        assert isinstance(command, list)
        assert command[0] == "python3" and command[1] == "-c"
        # Override allowed_roots inside the JSON payload so tests can run in pytest tmp_path
        payload = json.loads(command[3])
        payload["allowed_roots"] = self.allowed_roots
        proc = subprocess.run(
            [sys.executable, "-c", command[2], json.dumps(payload)],
            capture_output=True, text=True, timeout=timeout, shell=False,
        )
        return {"status": "success", "returncode": proc.returncode, "output": proc.stdout, "error": proc.stderr}


def test_arms_and_observation_surfaces_and_pkgfix3pilot():
    assert config.resolve_image("", ("pkgfix3pilot",)) == PKGFIX3_DIGEST
    assert arms.tools("") == ()
    assert common.observation_surface("") == "screenshot"

    assert arms.tools("spec_anchor") == ()
    assert common.observation_surface("spec_anchor") == "screenshot"
    assert "[TASK_CONTRACT]" in arms.addendum("spec_anchor")
    assert "[SPEC_CHECK]" in arms.addendum("spec_anchor")

    assert arms.tools("ro_aci") == ("inspect_guest",)
    assert common.observation_surface("ro_aci") == "screenshot+ro_aci_inspect"
    assert "inspect_guest" in arms.addendum("ro_aci")


def test_ro_aci_rejects_arbitrary_ops_and_shell_injection(tmp_path):
    log_file = tmp_path / "ro_aci_audit.jsonl"
    ctrl = _LocalSubprocessCtrl([str(tmp_path)])
    sess = ComputerSession(ctrl, max_steps=100)

    # Disallowed op
    out = ro_aci.inspect_guest(sess, ctrl, "run_shell", path="/home/user", log_path=str(log_file))
    assert "Rejected (unknown_op)" in out
    assert len(ctrl.calls) == 0  # rejected host-side before touching guest

    # Shell injection in gsettings_get
    for bad_schema, bad_key in [
        ("org.gnome; rm -rf /", "idle-dim"),
        ("org.gnome.desktop.interface", "$(whoami)"),
        ("org.gnome.desktop.interface", "key`id`"),
        ("org.gnome.desktop.interface", "key with space"),
    ]:
        out = ro_aci.inspect_guest(
            sess, ctrl, "gsettings_get", schema=bad_schema, key=bad_key, log_path=str(log_file)
        )
        assert "Rejected (invalid_gsettings_" in out
    assert len(ctrl.calls) == 0

    # All 5 rejections must be logged
    logs = [json.loads(l) for l in log_file.read_text().splitlines()]
    assert len(logs) == 5
    assert all(r["status"] == "rejected_host" for r in logs)
    assert sess.steps_used == 5


def test_ro_aci_blocks_symlink_escape_sensitive_paths_fifo_binary_and_zipbomb(tmp_path):
    log_file = tmp_path / "ro_aci_audit.jsonl"
    root = tmp_path / "home_user"
    root.mkdir()
    outside = tmp_path / "outside_secret.txt"
    outside.write_text("TOP_SECRET")

    # 1. Symlink escape
    esc = root / "escape.txt"
    esc.symlink_to(outside)

    # 2. Sensitive files inside allowed root
    ssh_dir = root / ".ssh"
    ssh_dir.mkdir()
    (ssh_dir / "id_rsa").write_text("PRIVATE_KEY")
    (root / "result_gold.txt").write_text("GOLD")
    (root / ".env").write_text("API_KEY=123")

    # 3. Binary file
    bin_f = root / "blob.bin"
    bin_f.write_bytes(b"\x00\x01\x02hello")

    # 4. FIFO (non-regular file)
    fifo = root / "my.fifo"
    os.mkfifo(fifo)

    # 5. Zip bomb (high ratio > 50)
    bomb = root / "bomb.xlsx"
    with zipfile.ZipFile(bomb, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("xl/sheet1.xml", "A" * (2 * 1024 * 1024))

    # 6. Valid docx and csv
    good_docx = root / "notes.docx"
    good_docx.write_bytes(make_minimal_docx_bytes("VISIBLE_DOCX_CONTENT"))
    good_csv = root / "table.csv"
    good_csv.write_text("colA,colB\n1,2\n3,4\n")

    ctrl = _LocalSubprocessCtrl([str(root.resolve())])
    sess = ComputerSession(ctrl, max_steps=100)

    # Symlink escape blocked guest-side by realpath
    r_esc = ro_aci.inspect_guest(sess, ctrl, "read_text", path=str(esc), log_path=str(log_file))
    assert "Rejected (outside_allowed_roots)" in r_esc

    # Sensitive files blocked
    for sp in (ssh_dir / "id_rsa", root / "result_gold.txt", root / ".env"):
        r_s = ro_aci.inspect_guest(sess, ctrl, "read_text", path=str(sp), log_path=str(log_file))
        assert "Rejected (denied_sensitive_path)" in r_s

    # Binary blocked
    r_bin = ro_aci.inspect_guest(sess, ctrl, "read_text", path=str(bin_f), log_path=str(log_file))
    assert "Rejected (binary_file)" in r_bin

    # FIFO blocked
    r_fifo = ro_aci.inspect_guest(sess, ctrl, "read_text", path=str(fifo), log_path=str(log_file))
    assert "Rejected (not_regular_file)" in r_fifo

    # Zip bomb blocked
    r_bomb = ro_aci.inspect_guest(sess, ctrl, "inspect_office", path=str(bomb), log_path=str(log_file))
    assert "Rejected (zip_ratio_limit)" in r_bomb

    # Valid docx & csv succeed
    r_doc = ro_aci.inspect_guest(sess, ctrl, "inspect_office", path=str(good_docx), log_path=str(log_file))
    assert "VISIBLE_DOCX_CONTENT" in r_doc
    r_csv = ro_aci.inspect_guest(sess, ctrl, "inspect_office", path=str(good_csv), log_path=str(log_file))
    assert "rows=3 cols=2" in r_csv

    # list_dir hides sensitive entries
    r_ls = ro_aci.inspect_guest(sess, ctrl, "list_dir", path=str(root), log_path=str(log_file))
    assert "notes.docx" in r_ls
    assert "id_rsa" not in r_ls
    assert "result_gold" not in r_ls
    assert ".env" not in r_ls


def test_ro_aci_respects_step_budget(tmp_path):
    ctrl = _LocalSubprocessCtrl([str(tmp_path)])
    sess = ComputerSession(ctrl, max_steps=1)
    sess.steps_used = 1
    out = ro_aci.inspect_guest(sess, ctrl, "list_windows", log_path=str(tmp_path / "log.jsonl"))
    assert "Step limit reached (1/1)" in out
    assert len(ctrl.calls) == 0


def test_spec_anchor_parser_ignores_internal_reasoning_and_reads_explicit_blocks(tmp_path):
    run_dir = tmp_path / "run_1"
    (run_dir / "rollout").mkdir(parents=True)
    # Put a fake [TASK_CONTRACT] inside an internal reasoning item (MUST BE IGNORED!)
    rollout_lines = [
        json.dumps({"type": "response_item", "payload": {"type": "reasoning", "summary": [{"text": "[TASK_CONTRACT] secret [/TASK_CONTRACT]"}]}}),
        json.dumps({"type": "response_item", "payload": {"type": "custom_tool_call_output", "output": "[TASK_CONTRACT] deliverables: file.xlsx; do_not_modify: headers [/TASK_CONTRACT]"}}),
    ]
    (run_dir / "rollout" / "rollout-001.jsonl").write_text("\n".join(rollout_lines) + "\n")
    (run_dir / "agent_output.txt").write_text("Done.\n[SPEC_CHECK] Verified file.xlsx, no extra headers. [/SPEC_CHECK]")
    (run_dir / "tool_audit.json").write_text(json.dumps({
        "tool_calls": [
            {"event": "item.completed", "arguments": {"action": "type", "text": "hello"}},
            {"event": "item.completed", "arguments": {"action": "screenshot"}},
        ]
    }))

    res = parse_spec_anchor_run(run_dir)
    assert res["uses_internal_reasoning"] is False
    assert res["has_explicit_task_contract"] is True
    assert len(res["contract_blocks"]) == 1
    assert "secret" not in res["contract_blocks"][0]
    assert res["has_explicit_spec_check"] is True
    assert res["readonly_checks_after_last_mutation"] == 1


def test_ro_aci_blocks_daytona_tmp_files_and_protocol_uuids_are_valid_and_disjoint_from_confirmation(tmp_path):
    ctrl = _LocalSubprocessCtrl([str(tmp_path)])
    sess = ComputerSession(ctrl, max_steps=10)
    for bad in ("/tmp/daytona-daemon.log", "/tmp/daytona_repl_worker.py"):
        out = ro_aci.inspect_guest(sess, ctrl, "read_text", path=bad, log_path=str(tmp_path / "log.jsonl"))
        assert "Rejected (denied_sensitive_path)" in out

    repo = Path(__file__).resolve().parents[4]
    proto = json.loads((Path(__file__).resolve().parent / "protocol_frozen.json").read_text())
    all_valid = {json.loads(l)["id"] for l in (repo / "benchmarks/osworld/data/osworld_verified.jsonl").read_text().splitlines()}
    conf_raw = json.loads((repo / "benchmarks/osworld/campaign_analysis/dossier_neon_20261124/campioni/insieme_conferma.json").read_text())
    conf_ids = set(conf_raw.get("task_ids") or conf_raw.get("ids") or [x["task_id"] if isinstance(x, dict) else x for x in conf_raw.get("task", conf_raw.get("tasks", []))])

    selected = [proto["smoke_runs"]["task_id"]] + [t["task_id"] for t in proto["pilot_tasks"]]
    assert len(selected) == len(set(selected)) == 9
    for tid in selected:
        assert tid in all_valid, f"UUID not in osworld_verified.jsonl: {tid}"
        assert tid not in conf_ids, f"UUID leaks confirmation set: {tid}"
