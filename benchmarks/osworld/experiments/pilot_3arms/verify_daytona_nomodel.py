"""Model-free Daytona environment verification for pkgfix2 vs pkgfix3.

Verifies (with zero LLM calls and zero evaluator edits):
  1. DISPLAY, X11 sockets, and GUI app launch under inherited DISPLAY, DISPLAY=:0, DISPLAY=:99.
  2. gsettings set/get persistence across separate processes (O3) + keyfile location.
  3. LibreOffice edit + ctrl+s postconfig save: dialog presence AND actual XML text persistence (O4).
  4. Runtime contents of /home/user and /tmp (for RO-ACI security contract verification).

Enforces a real SIGALRM + deadline watchdog (covering provisioning, setup, and tests) that
interrupts execution and runs ID-scoped teardown deleting ONLY sandboxes created by this script.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import signal
import sys
import time
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

# Ensure repo root is importable when run as a script
REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

PKGFIX2_DIGEST = (
    "ghcr.io/longobucco/osworld-ab@sha256:"
    "d44d8858ae60adcc81db7d4c2241f0c8b2c910ee1a25479856b092169967c33b"
)
PKGFIX3_DIGEST = (
    "ghcr.io/longobucco/osworld-ab@sha256:"
    "5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e"
)

# Published Daytona Linux sandbox pricing (per-second billing):
# $0.0504/vCPU-h, $0.0162/GiB-RAM-h, $0.000108/GiB-disk-h (first 5 GiB free).
DAYTONA_VCPU_PER_H = 0.0504
DAYTONA_RAM_GIB_PER_H = 0.0162
DAYTONA_DISK_GIB_PER_H = 0.000108
DAYTONA_FREE_DISK_GIB = 5


class WatchdogTimeout(TimeoutError):
    """Raised when the per-sandbox wall-clock watchdog fires."""


def estimate_sandbox_cost_usd(
    seconds: float, *, cpu: int = 4, memory_gib: int = 8, disk_gib: int = 10
) -> float:
    billable_disk = max(0, disk_gib - DAYTONA_FREE_DISK_GIB)
    hourly = (
        cpu * DAYTONA_VCPU_PER_H
        + memory_gib * DAYTONA_RAM_GIB_PER_H
        + billable_disk * DAYTONA_DISK_GIB_PER_H
    )
    return round(hourly * (seconds / 3600.0), 6)


def check_budget_cap(
    n_sandboxes: int,
    max_seconds_per_sandbox: int,
    max_budget_usd: float,
    *,
    cpu: int = 4,
    memory_gib: int = 8,
    disk_gib: int = 10,
) -> dict[str, Any]:
    worst_per_sb = estimate_sandbox_cost_usd(
        max_seconds_per_sandbox, cpu=cpu, memory_gib=memory_gib, disk_gib=disk_gib
    )
    worst_total = round(worst_per_sb * n_sandboxes, 6)
    return {
        "n_sandboxes": n_sandboxes,
        "max_seconds_per_sandbox": max_seconds_per_sandbox,
        "cpu": cpu,
        "memory_gib": memory_gib,
        "disk_gib": disk_gib,
        "worst_case_per_sandbox_usd": worst_per_sb,
        "worst_case_total_usd": worst_total,
        "authorized_cap_usd": max_budget_usd,
        "within_cap": worst_total <= max_budget_usd,
    }


def make_minimal_docx_bytes(initial_text: str) -> bytes:
    """Create a minimal valid .docx archive in pure Python stdlib."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>",
        )
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="word/document.xml"/>'
            "</Relationships>",
        )
        zf.writestr(
            "word/document.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f"<w:body><w:p><w:r><w:t>{initial_text}</w:t></w:r></w:p></w:body>"
            "</w:document>",
        )
    return buf.getvalue()


def run_with_watchdog(
    max_seconds: int,
    create_fn: Callable[[Callable[[str], None]], Any],
    work_fn: Callable[[Any, Callable[[], float]], dict[str, Any]],
    teardown_fn: Callable[[str], dict[str, Any]],
) -> dict[str, Any]:
    """Run create_fn + work_fn under a real SIGALRM watchdog and ALWAYS run ID-scoped teardown.

    `create_fn(on_id)` must call `on_id(sandbox_id)` as soon as a sandbox ID exists so teardown
    runs even if provisioning hangs mid-way.
    """
    created_ids: list[str] = []
    started = time.monotonic()
    deadline = started + max_seconds

    def on_id(sb_id: str) -> None:
        if sb_id and sb_id not in created_ids:
            created_ids.append(sb_id)

    def remaining_s() -> float:
        rem = deadline - time.monotonic()
        if rem <= 0:
            raise WatchdogTimeout(f"Watchdog deadline ({max_seconds}s) exceeded")
        return rem

    def _alarm_handler(signum, frame):
        raise WatchdogTimeout(f"SIGALRM watchdog fired after {max_seconds}s")

    prev_handler = signal.signal(signal.SIGALRM, _alarm_handler)
    signal.alarm(max(1, int(max_seconds)))

    result: dict[str, Any] = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "max_seconds": max_seconds,
        "timed_out": False,
        "error": None,
        "tests": {},
        "sandbox_ids": [],
        "teardown": [],
    }
    try:
        ctx = create_fn(on_id)
        remaining_s()
        result["tests"] = work_fn(ctx, remaining_s)
    except WatchdogTimeout as exc:
        result["timed_out"] = True
        result["error"] = str(exc)
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, prev_handler)
        result["sandbox_ids"] = list(created_ids)
        for sb_id in created_ids:
            try:
                td = teardown_fn(sb_id)
            except Exception as exc:
                td = {"sandbox_id": sb_id, "deleted": False, "error": f"{type(exc).__name__}: {exc}"}
            result["teardown"].append(td)
        elapsed = round(time.monotonic() - started, 2)
        result["elapsed_seconds"] = elapsed
        result["estimated_infra_cost_usd"] = estimate_sandbox_cost_usd(elapsed)
        result["finished_at"] = datetime.now(timezone.utc).isoformat()
    return result


def _run_probe_suite(ctrl, out_dir: Path, label: str, remaining_s: Callable[[], float]) -> dict[str, Any]:
    """Execute the 4 model-free verification probes on a live OSWorld controller."""
    out: dict[str, Any] = {}

    def sh(cmd: str, timeout: int = 30) -> dict[str, Any]:
        rem = remaining_s()
        return ctrl.run(["bash", "-lc", cmd], timeout=min(timeout, max(5, int(rem))))

    # 1. Environment & DISPLAY + GUI launch verification
    remaining_s()
    env_rec = sh(
        "env | grep -E '^(DISPLAY|XDG_CONFIG_HOME|GSETTINGS_BACKEND|HOME|DBUS_SESSION_BUS_ADDRESS|USER)=' | sort; "
        "echo '---X11---'; ls -la /tmp/.X11-unix 2>&1"
    )
    launch_results = {}
    for mode, prefix in [("inherited", ""), ("display_0", "DISPLAY=:0 "), ("display_99", "DISPLAY=:99 ")]:
        remaining_s()
        marker = f"PROBE_{mode.upper()}"
        rec = sh(
            f"{prefix}xterm -title {marker} -e 'sleep 6' >/tmp/{marker}.log 2>&1 & "
            f"pid=$!; sleep 2; "
            f"alive=$(kill -0 $pid 2>/dev/null && echo yes || echo no); "
            f"wm=$(wmctrl -lx 2>&1 | grep -F {marker} || true); "
            f"err=$(cat /tmp/{marker}.log 2>/dev/null || true); "
            f"kill $pid 2>/dev/null || true; "
            f"printf 'ALIVE=%s\\nWM=%s\\nERR=%s\\n' \"$alive\" \"$wm\" \"$err\""
        )
        launch_results[mode] = {
            "returncode": rec.get("returncode"),
            "output": (rec.get("output") or "").strip(),
        }
    out["test1_display"] = {
        "env_and_sockets": (env_rec.get("output") or "").strip(),
        "xterm_launch": launch_results,
    }

    # 2. gsettings set/get across separate processes (O3)
    remaining_s()
    gsettings_tests = [
        ("bedcedc4_idle_dim", "org.gnome.settings-daemon.plugins.power", "idle-dim", "false"),
        ("3ce045a0_text_scale", "org.gnome.desktop.interface", "text-scaling-factor", "1.5"),
        ("3ce045a0_magnifier", "org.gnome.desktop.a11y.applications", "screen-magnifier-enabled", "true"),
        ("f9be0997_color_scheme", "org.gnome.desktop.interface", "color-scheme", "'prefer-dark'"),
        ("ec4e3f68_gnome_shell", "org.gnome.shell", "favorite-apps", "[]"),
    ]
    gs_out = {}
    for name, schema, key, val in gsettings_tests:
        remaining_s()
        before = ctrl.run(["gsettings", "get", schema, key], timeout=15)
        set_r = ctrl.run(["gsettings", "set", schema, key, val], timeout=15)
        # Separate process read-back (matches official getter/postconfig)
        after = ctrl.run(["gsettings", "get", schema, key], timeout=15)
        gs_out[name] = {
            "schema": schema,
            "key": key,
            "set_value": val,
            "before": (before.get("output") or before.get("error") or "").strip(),
            "set_rc": set_r.get("returncode"),
            "set_err": (set_r.get("error") or "").strip(),
            "after_separate_proc": (after.get("output") or after.get("error") or "").strip(),
            "after_rc": after.get("returncode"),
        }
    keyfile_loc = sh(
        "for p in /home/user/.config/glib-2.0/settings/keyfile /opt/osw_xdg_unused/glib-2.0/settings/keyfile; do "
        "echo \"=== $p ===\"; [ -f \"$p\" ] && cat \"$p\" || echo ABSENT; done"
    )
    out["test2_gsettings"] = {
        "keys": gs_out,
        "keyfile_paths": (keyfile_loc.get("output") or "").strip(),
    }

    # 3. LibreOffice edit + ctrl+s postconfig save: dialog + actual XML persistence (O4)
    remaining_s()
    import base64
    init_marker = "INITIAL_SENTINEL_VALUE"
    edit_marker = "EDITED_PERSISTED_MARKER"
    docx_b64 = base64.b64encode(make_minimal_docx_bytes(init_marker)).decode()
    setup_doc = sh(
        f"python3 -c \"import base64, pathlib; "
        f"p = pathlib.Path('/home/user/Desktop/probe_doc.docx'); "
        f"p.write_bytes(base64.b64decode('{docx_b64}')); print(p.stat().st_size)\""
    )
    hash_before = sh("sha256sum /home/user/Desktop/probe_doc.docx")
    # Launch LibreOffice Writer with the docx
    sh("libreoffice --writer /home/user/Desktop/probe_doc.docx >/tmp/lo_probe.log 2>&1 &")
    # Wait up to 20s for LibreOffice window
    win_wait = sh(
        "for i in $(seq 1 20); do "
        "  if wmctrl -lx | grep -iq 'libreoffice\\|soffice\\|probe_doc'; then wmctrl -lx; break; fi; "
        "  sleep 1; "
        "done"
    )
    time.sleep(2)
    # Focus document canvas, type marker, press ctrl+s (exact postconfig pattern)
    py_edit = (
        "import pyautogui, time; "
        "pyautogui.FAILSAFE=False; "
        "pyautogui.click(960, 540); time.sleep(0.5); "
        f"pyautogui.typewrite(' {edit_marker}', interval=0.02); time.sleep(0.5); "
        "pyautogui.hotkey('ctrl', 's'); time.sleep(2.5)"
    )
    edit_rec = ctrl.run(["python3", "-c", py_edit], timeout=30)
    wins_after_ctrls = sh("wmctrl -lx")
    shot_path = out_dir / f"{label}_office_after_ctrls.png"
    try:
        shot_path.write_bytes(ctrl.screenshot())
        shot_saved = str(shot_path)
    except Exception as exc:
        shot_saved = f"ERROR: {exc}"
    hash_after = sh("sha256sum /home/user/Desktop/probe_doc.docx")
    xml_check = sh(
        "python3 -c \"import zipfile; "
        "z=zipfile.ZipFile('/home/user/Desktop/probe_doc.docx'); "
        "txt=z.read('word/document.xml').decode('utf-8', 'replace'); "
        f"print('HAS_INIT=', '{init_marker}' in txt); "
        f"print('HAS_EDIT=', '{edit_marker}' in txt); "
        "print('XML_SNIP=', txt[:400])\""
    )
    out["test3_office_save"] = {
        "setup_bytes": (setup_doc.get("output") or "").strip(),
        "window_wait": (win_wait.get("output") or "").strip(),
        "edit_rc": edit_rec.get("returncode"),
        "windows_after_ctrls": (wins_after_ctrls.get("output") or "").strip(),
        "screenshot_after_ctrls": shot_saved,
        "sha256_before": (hash_before.get("output") or "").strip(),
        "sha256_after": (hash_after.get("output") or "").strip(),
        "xml_persistence_check": (xml_check.get("output") or "").strip(),
        "libreoffice_profile_exists": (sh("ls -la /home/user/.config/libreoffice/4/user/registrymodifications.xcu 2>&1").get("output") or "").strip(),
    }

    # 4. Runtime inventory of /home/user and /tmp (for RO-ACI security contract)
    remaining_s()
    inv = sh(
        "echo '=== /home/user (maxdepth 3) ==='; "
        "find /home/user -maxdepth 3 2>/dev/null | head -n 120; "
        "echo '=== /tmp (maxdepth 2) ==='; "
        "find /tmp -maxdepth 2 2>/dev/null | head -n 80"
    )
    out["test4_runtime_paths"] = (inv.get("output") or "").strip()
    return out


def verify_live(images: list[tuple[str, str]], max_seconds: int, max_budget_usd: float, out_dir: Path) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    budget = check_budget_cap(len(images), max_seconds, max_budget_usd)
    report: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "budget_preflight": budget,
        "runs": {},
    }
    if not budget["within_cap"]:
        report["aborted"] = "Worst-case cost exceeds authorized cap; zero sandboxes created."
        (out_dir / "daytona_nomodel_report.json").write_text(json.dumps(report, indent=2))
        return report

    from benchmarks.osworld.env import sandbox as sb_mod
    client = sb_mod._client()

    for label, digest in images:
        sb_holder: dict[str, Any] = {}

        def create_fn(on_id: Callable[[str], None]):
            def _on_created(sb):
                sb_holder["sb"] = sb
                on_id(sb.id)

            sb, ctrl = sb_mod.provision(image=digest, on_created=_on_created)
            sb_holder["sb"] = sb
            on_id(sb.id)
            return ctrl

        def work_fn(ctrl, remaining_s: Callable[[], float]):
            return _run_probe_suite(ctrl, out_dir, label, remaining_s)

        def teardown_fn(sb_id: str) -> dict[str, Any]:
            sb = sb_holder.get("sb")
            delete_err = None
            try:
                if sb is not None and getattr(sb, "id", None) == sb_id:
                    sb.delete()
                else:
                    client.delete(client.get(sb_id))
            except Exception as exc:
                delete_err = f"{type(exc).__name__}: {exc}"
            # Verify ONLY our specific sandbox ID is no longer active/billable
            still_present = False
            post_state = "deleted_or_absent"
            try:
                remaining_list = client.list()
                for item in remaining_list:
                    if getattr(item, "id", None) == sb_id:
                        st = str(getattr(item, "state", ""))
                        post_state = st
                        still_present = not any(k in st.upper() for k in ("DELETED", "ARCHIVED", "DESTROYED"))
                        break
            except Exception as exc:
                post_state = f"list_check_error: {exc}"
            return {
                "sandbox_id": sb_id,
                "delete_error": delete_err,
                "still_active_or_billable": still_present,
                "post_state": post_state,
            }

        res = run_with_watchdog(max_seconds, create_fn, work_fn, teardown_fn)
        res["image_digest"] = digest
        report["runs"][label] = res

    report["total_estimated_infra_cost_usd"] = round(
        sum(r.get("estimated_infra_cost_usd", 0.0) for r in report["runs"].values()), 6
    )
    (out_dir / "daytona_nomodel_report.json").write_text(json.dumps(report, indent=2))
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", nargs="+", choices=["pkgfix2", "pkgfix3"], default=["pkgfix2", "pkgfix3"])
    ap.add_argument("--max-seconds", type=int, default=600)
    ap.add_argument("--max-budget-usd", type=float, default=0.25)
    ap.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent / "daytona_probe_out")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    digest_map = {"pkgfix2": PKGFIX2_DIGEST, "pkgfix3": PKGFIX3_DIGEST}
    selected = [(name, digest_map[name]) for name in args.images]
    budget = check_budget_cap(len(selected), args.max_seconds, args.max_budget_usd)
    print(json.dumps(budget, indent=2))
    if args.dry_run:
        return 0 if budget["within_cap"] else 2
    rep = verify_live(selected, args.max_seconds, args.max_budget_usd, args.out_dir)
    print(json.dumps({
        "total_estimated_infra_cost_usd": rep.get("total_estimated_infra_cost_usd"),
        "runs": {
            k: {
                "elapsed_seconds": v.get("elapsed_seconds"),
                "timed_out": v.get("timed_out"),
                "error": v.get("error"),
                "sandbox_ids": v.get("sandbox_ids"),
                "teardown": v.get("teardown"),
            }
            for k, v in rep.get("runs", {}).items()
        },
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
