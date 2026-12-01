#!/usr/bin/env python3
"""
O3 Full Null-Agent Evaluation (361 OSWorld-Verified tasks, pkgfix2, c=2).

Runs the official OSWorld environment + official `null_agent.run` (zero LLM calls,
zero model quota) across all 361 official OSWorld-Verified tasks at concurrency=4.

Key safeguards:
  1. Descriptive-only: includes all 361 tasks (including E1) strictly to audit
     evaluator false positives, infeasible tasks, infra/setup reliability, timings,
     and Daytona cost; NEVER used to select or modify E1.
  2. Synchronous post-teardown cleanup: captures each task's exact Daytona sandbox
     handle, calls `sb.delete()`, verifies deletion via materialized `list(client.list())`,
     and retries up to 4 times if the sandbox remains active.
  3. Hard leak stop guard: tracks all currently owned worker sandbox IDs; if more
     than 1 residual/unowned active sandbox (`STARTED`/`RUNNING`/`STARTING`) is
     detected (or `> 1` failed-delete leaked sandbox), immediately halts new task
     submissions (`stop_event.set()`) and exits with code 11.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import statistics
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError, as_completed
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT))

PINNED_IMAGE = (
    "ghcr.io/longobucco/osworld-ab@"
    "sha256:d44d8858ae60adcc81db7d4c2241f0c8b2c910ee1a25479856b092169967c33b"
)
os.environ.setdefault("OSW_IMAGE", PINNED_IMAGE)
os.environ.pop("OSW_SYSTEM_SUFFIX", None)
os.environ.setdefault("OSW_ALLOW_HOST_CONCURRENCY", "1")

from benchmarks.osworld import config, tasks as osw_tasks
from benchmarks.osworld.env import sandbox as osw_sandbox
from benchmarks.osworld.runners import null_agent
from core.environment import Env

EXP_DIR = Path(__file__).resolve().parent
EXPOSURE_CSV = (
    REPO_ROOT
    / "benchmarks/osworld/experiments/consolidation_20261126/exposure_registry_361.csv"
)
MANIFEST_JSONL = EXP_DIR / "o3_full_361_pkgfix2_manifest.jsonl"
REPORT_MD = EXP_DIR / "O3_FULL_361_PKGFIX2_REPORT.md"
SUMMARY_JSON = EXP_DIR / "o3_full_361_pkgfix2_summary.json"

DAYTONA_HOURLY_USD = 0.3317  # 4 vCPU, 8 GB RAM, 10 GB disk
MAX_DELETE_ATTEMPTS = 4
DELETE_POLL_SLEEP_S = 2.5
MAX_LEAKED_ACTIVE_ALLOWED = 1  # Hard stop if > 1 residual active sandbox


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_active_state(state_obj) -> bool:
    s = str(state_obj).upper()
    return any(k in s for k in ("STARTED", "RUNNING", "STARTING"))


def list_all_sandboxes():
    """Return materialized list of Daytona sandboxes."""
    return list(osw_sandbox._client().list())


def list_running_sandbox_ids() -> list[str]:
    sbs = list_all_sandboxes()
    return [s.id for s in sbs if _is_active_state(getattr(s, "state", ""))]


def delete_and_verify(sb) -> tuple[str, int, str | None]:
    """Synchronously delete `sb` and verify absence via `list(client.list())`."""
    sb_id = sb.id
    last_err = None
    for attempt in range(1, MAX_DELETE_ATTEMPTS + 1):
        try:
            sb.delete()
        except Exception as e:
            msg = str(e)
            if "not found" in msg.lower():
                return "ABSENT_DELETED", attempt, None
            last_err = f"attempt {attempt} delete err: {msg}"

        time.sleep(DELETE_POLL_SLEEP_S)

        try:
            sbs = list_all_sandboxes()
            match = next((s for s in sbs if s.id == sb_id), None)
            if match is None:
                return "ABSENT_DELETED", attempt, None
            st = str(getattr(match, "state", ""))
            if "ARCHIVED" in st.upper() or "DESTROYED" in st.upper():
                return "ABSENT_DELETED", attempt, None
            # Still exists (e.g. STARTED/STOPPED/DELETING); refresh handle & retry
            sb = match
            last_err = f"attempt {attempt} still present state={st}"
        except Exception as e:
            last_err = f"attempt {attempt} list err: {e}"

    return "LEAKED_ACTIVE", MAX_DELETE_ATTEMPTS, last_err


def load_exposure_map() -> dict[str, dict]:
    out = {}
    with EXPOSURE_CSV.open() as f:
        for r in csv.DictReader(f):
            out[r["task_id"]] = {
                "app": r["app"],
                "infeasible_flag": int(r["infeasible_flag"]),
                "in_E1_55": int(r["in_E1_55"]),
                "baseline_profile": r["baseline_profile"],
            }
    return out


def load_completed_records() -> dict[str, dict]:
    done: dict[str, dict] = {}
    if MANIFEST_JSONL.exists():
        for line in MANIFEST_JSONL.read_text().splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            if rec.get("event") == "task_done" and rec.get("status") == "COMPLETED":
                done[rec["task_id"]] = rec
    return done


def write_report(records: list[dict], wall_elapsed_s: float, final_running: list[str], stop_reason: str | None) -> None:
    n = len(records)
    if n == 0:
        return

    verdicts: dict[str, int] = {}
    for r in records:
        v = r.get("verdict") or "UNKNOWN"
        verdicts[v] = verdicts.get(v, 0) + 1

    prov = [r["provision_seconds"] for r in records if r.get("provision_seconds") is not None]
    setup = [r["setup_seconds"] for r in records if r.get("setup_seconds") is not None]
    neval = [r["null_eval_seconds"] for r in records if r.get("null_eval_seconds") is not None]
    teard = [r["teardown_seconds"] for r in records if r.get("teardown_seconds") is not None]
    task_walls = [r["total_wall_seconds"] for r in records]

    vm_hours = sum(task_walls) / 3600.0
    total_usd = vm_hours * DAYTONA_HOURLY_USD
    clean_cnt = sum(1 for r in records if r.get("cleanup_status") == "ABSENT_DELETED")
    retried_cnt = sum(1 for r in records if (r.get("delete_attempts") or 0) > 1)
    leaked_recs = [r for r in records if r.get("cleanup_status") != "ABSENT_DELETED"]

    success_recs = [r for r in records if r.get("verdict") == "SUCCESS"]
    infeasible_recs = [r for r in records if r.get("infeasible_flag") == 1]
    inf_verdicts: dict[str, int] = {}
    for r in infeasible_recs:
        v = r.get("verdict") or "UNKNOWN"
        inf_verdicts[v] = inf_verdicts.get(v, 0) + 1

    err_recs = [r for r in records if r.get("verdict") not in ("FAILURE", "SUCCESS")]

    # App breakdown
    by_app: dict[str, list[dict]] = {}
    for r in records:
        by_app.setdefault(r["app"], []).append(r)

    summary = {
        "generated_utc": utc_now(),
        "image": PINNED_IMAGE,
        "system_name": config.NULL_SYSTEM_NAME,
        "tasks_completed": n,
        "verdicts": verdicts,
        "null_success_count": len(success_recs),
        "null_success_task_ids": [r["task_id"] for r in success_recs],
        "infeasible_count": len(infeasible_recs),
        "infeasible_verdicts": inf_verdicts,
        "non_standard_verdict_count": len(err_recs),
        "cleanup_absent_deleted": clean_cnt,
        "cleanup_retried_gt1": retried_cnt,
        "cleanup_leaked_count": len(leaked_recs),
        "final_running_sandboxes": final_running,
        "stop_reason": stop_reason,
        "wall_elapsed_seconds": round(wall_elapsed_s, 1),
        "total_vm_hours": round(vm_hours, 3),
        "estimated_daytona_usd": round(total_usd, 3),
        "mean_task_seconds": round(statistics.mean(task_walls), 2),
        "median_task_seconds": round(statistics.median(task_walls), 2),
    }
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2) + "\n")

    lines = [
        "# O3 Full Null-Agent Audit Report — pkgfix2 (361 OSWorld-Verified Tasks)",
        "",
        f"- **Generated (UTC)**: `{summary['generated_utc']}`",
        f"- **Image**: `{PINNED_IMAGE}`",
        f"- **System tree**: `{config.NULL_SYSTEM_NAME}` (zero LLM calls, zero model quota)",
        "- **Scope & Epistemic Guard**: Includes all 361 official OSWorld-Verified tasks strictly for **descriptive environment/evaluator auditing**; results are **NOT** used to select, filter, or modify the confirmatory E1 split.",
        f"- **Stop status**: `{stop_reason or 'COMPLETED_NORMALLY'}`",
        "",
        "## 1. Executive Summary",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Tasks completed | `{n}/361` |",
        f"| Verdicts breakdown | `{json.dumps(verdicts, sort_keys=True)}` |",
        f"| Null-agent `SUCCESS` (evaluator false positives) | **`{len(success_recs)}/{n}`** (`{100.0*len(success_recs)/n:.2f}%`) |",
        f"| Infeasible tasks (`infeasible_flag=1`) | `{len(infeasible_recs)}` (`{json.dumps(inf_verdicts, sort_keys=True)}`) |",
        f"| Infra/Eval/Harness errors | `{len(err_recs)}` |",
        f"| Synchronous cleanup verified (`ABSENT_DELETED`) | `{clean_cnt}/{n}` (`{retried_cnt}` needed >1 delete attempt) |",
        f"| Leaked sandboxes during run | `{len(leaked_recs)}` |",
        f"| Final post-run `STARTED`/`RUNNING` sandboxes | `{len(final_running)}` (`{final_running}`) |",
        f"| Provision time (mean / median / max) | `{statistics.mean(prov):.1f}s` / `{statistics.median(prov):.1f}s` / `{max(prov):.1f}s` |" if prov else "| Provision time | N/A |",
        f"| Setup time (mean / median / max) | `{statistics.mean(setup):.1f}s` / `{statistics.median(setup):.1f}s` / `{max(setup):.1f}s` |" if setup else "| Setup time | N/A |",
        f"| Null-agent + scoring (mean / median / max) | `{statistics.mean(neval):.1f}s` / `{statistics.median(neval):.1f}s` / `{max(neval):.1f}s` |" if neval else "| Null-agent + scoring | N/A |",
        f"| Teardown + sync verify (mean / median / max) | `{statistics.mean(teard):.2f}s` / `{statistics.median(teard):.2f}s` / `{max(teard):.2f}s` |" if teard else "| Teardown | N/A |",
        f"| Wall time per task (mean / median / max) | `{statistics.mean(task_walls):.1f}s` / `{statistics.median(task_walls):.1f}s` / `{max(task_walls):.1f}s` |",
        f"| Total campaign wall time (`c=4`) | `{wall_elapsed_s/3600.0:.2f} h` (`{wall_elapsed_s/60.0:.1f} min`) |",
        f"| Total Daytona VM-hours | `{vm_hours:.2f} VM-h` |",
        f"| Estimated Daytona cost (`$0.3317/h`) | **`${total_usd:.2f}`** |",
        "",
        "## 2. Null-Agent `SUCCESS` Tasks (Evaluator False Positives)",
        "",
    ]

    if not success_recs:
        lines.append("None (`0` tasks scored `SUCCESS` under `null_agent`).")
    else:
        lines += [
            "| # | Task ID | App | Infeasible | Score | Baseline Profile | Eval Reason |",
            "|---:|---|---|---:|---:|---|---|",
        ]
        for i, r in enumerate(sorted(success_recs, key=lambda x: (x["app"], x["task_id"])), 1):
            reason = str(r.get("eval_reason") or "").replace("|", "/")[:120]
            lines.append(
                f"| {i} | `{r['task_id']}` | `{r['app']}` | {r['infeasible_flag']} | {r.get('score')} | `{r['baseline_profile']}` | {reason} |"
            )

    lines += [
        "",
        "## 3. Infeasible Tasks (`infeasible_flag = 1`)",
        "",
        f"Total infeasible tasks audited: `{len(infeasible_recs)}` — verdicts: `{json.dumps(inf_verdicts, sort_keys=True)}`.",
        "(`null_agent` emits `DONE`, not `INFEASIBLE`, so a sound infeasible evaluator scores `FAILURE`.)",
        "",
    ]
    inf_non_fail = [r for r in infeasible_recs if r.get("verdict") != "FAILURE"]
    if inf_non_fail:
        lines += [
            "Infeasible tasks with non-`FAILURE` verdict:",
            "",
            "| Task ID | App | Verdict | Score | Reason |",
            "|---|---|---|---:|---|",
        ]
        for r in sorted(inf_non_fail, key=lambda x: x["task_id"]):
            reason = str(r.get("eval_reason") or r.get("error") or "").replace("|", "/")[:120]
            lines.append(f"| `{r['task_id']}` | `{r['app']}` | `{r['verdict']}` | {r.get('score')} | {reason} |")
    else:
        lines.append("All infeasible tasks scored `FAILURE` under `null_agent` (`0` anomalies).")

    lines += [
        "",
        "## 4. App-Stratified Breakdown",
        "",
        "| App | N | FAILURE | SUCCESS | Errors | Infeasible | Mean Wall (s) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for app in sorted(by_app.keys(), key=lambda a: (-len(by_app[a]), a)):
        grp = by_app[app]
        n_f = sum(1 for r in grp if r.get("verdict") == "FAILURE")
        n_s = sum(1 for r in grp if r.get("verdict") == "SUCCESS")
        n_e = len(grp) - n_f - n_s
        n_i = sum(1 for r in grp if r.get("infeasible_flag") == 1)
        mw = statistics.mean(r["total_wall_seconds"] for r in grp)
        lines.append(f"| `{app}` | {len(grp)} | {n_f} | {n_s} | {n_e} | {n_i} | {mw:.1f} |")

    lines += [
        "",
        "## 5. Non-Standard Verdicts (Infra / Setup / Eval / Harness Errors)",
        "",
    ]
    if not err_recs:
        lines.append("None (`0` infra/setup/eval/harness errors across all completed tasks).")
    else:
        lines += [
            "| Task ID | App | Verdict | Setup Error | Error / Reason |",
            "|---|---|---|---|---|",
        ]
        for r in sorted(err_recs, key=lambda x: x["task_id"]):
            se = str(r.get("setup_error") or "").replace("|", "/")[:100]
            er = str(r.get("error") or r.get("eval_reason") or "").replace("|", "/")[:120]
            lines.append(f"| `{r['task_id']}` | `{r['app']}` | `{r['verdict']}` | {se} | {er} |")

    lines += [
        "",
        "## 6. Residual / Leaked Sandboxes Audit",
        "",
    ]
    if not leaked_recs and not final_running:
        lines.append("`0` leaked sandboxes during the campaign and `0` `STARTED`/`RUNNING` sandboxes remaining at completion.")
    else:
        lines.append(f"- Leaked during run: `{len(leaked_recs)}`")
        for r in leaked_recs:
            lines.append(f"  - `{r['task_id'][:8]}` sandbox `{r.get('sandbox_id')}` status=`{r.get('cleanup_status')}` detail=`{r.get('cleanup_detail')}`")
        lines.append(f"- Final `STARTED`/`RUNNING` sandboxes: `{final_running}`")

    lines.append("")
    REPORT_MD.write_text("\n".join(lines) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--concurrency", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0, help="0 = all 361 tasks")
    args = ap.parse_args()

    all_tasks = sorted(osw_tasks.load_tasks(), key=lambda t: t["id"])
    exp_map = load_exposure_map()
    assert len(all_tasks) == 361, f"Expected 361 tasks, got {len(all_tasks)}"

    completed_map = load_completed_records()
    todo = [t for t in all_tasks if t["id"] not in completed_map]
    if args.limit > 0:
        todo = todo[: args.limit]

    print(
        f"[O3-FULL] System={config.NULL_SYSTEM_NAME} Image={config.IMAGE} "
        f"Concurrency={args.concurrency} Total={len(all_tasks)} AlreadyDone={len(completed_map)} Todo={len(todo)}",
        flush=True,
    )

    pre_running = list_running_sandbox_ids()
    print(f"[O3-FULL] Pre-flight running sandboxes: {len(pre_running)} {pre_running}", flush=True)
    if len(pre_running) > MAX_LEAKED_ACTIVE_ALLOWED:
        print(
            f"[O3-FULL] ERROR: {len(pre_running)} running sandboxes exist before start "
            f"(> {MAX_LEAKED_ACTIVE_ALLOWED} allowed for co-running Block B); aborting.",
            file=sys.stderr,
        )
        return 2

    manifest_lock = threading.Lock()
    state_lock = threading.Lock()
    active_owned_ids: set[str] = set()
    leaked_ids: set[str] = set()
    stop_event = threading.Event()
    stop_reason_holder: list[str] = []
    done_counter = [len(completed_map)]

    def append_manifest(obj: dict) -> None:
        with manifest_lock:
            with MANIFEST_JSONL.open("a") as f:
                f.write(json.dumps(obj) + "\n")

    append_manifest(
        {
            "event": "o3_start",
            "utc": utc_now(),
            "concurrency": args.concurrency,
            "total_tasks": len(all_tasks),
            "already_done": len(completed_map),
            "todo": len(todo),
            "image": config.IMAGE,
            "system_name": config.NULL_SYSTEM_NAME,
        }
    )

    t_campaign_0 = time.monotonic()

    def run_one(task: dict, stagger_idx: int) -> dict | None:
        if stagger_idx < args.concurrency:
            time.sleep(stagger_idx * 3.0)
        if stop_event.is_set():
            return None

        tid = task["id"]
        meta = exp_map.get(tid, {"app": osw_tasks.bucket_of(task), "infeasible_flag": 0, "in_E1_55": 0, "baseline_profile": "unknown"})
        out_dir = config.RESULTS_DIR / config.NULL_SYSTEM_NAME / tid / "run_1"
        out_dir.mkdir(parents=True, exist_ok=True)

        t_start = time.monotonic()
        started_at = utc_now()
        holder: dict = {}
        prov_s = None
        setup_s = None
        null_eval_s = None
        teardown_s = None
        setup_err = None
        verdict = None
        score = None
        eval_reason = None
        err_msg = None
        sb_id = None
        cleanup_status = "NO_SANDBOX"
        delete_attempts = 0
        cleanup_detail = None

        ex_prov = ThreadPoolExecutor(max_workers=1)
        try:
            # Wrap provision to register sb.id as soon as created
            fut = ex_prov.submit(osw_sandbox._provision_and_configure, task, holder)
            try:
                ctrl, setup_err = fut.result(timeout=osw_sandbox._PROVISION_TIMEOUT_S)
            except FutureTimeoutError:
                raise RuntimeError(
                    f"sandbox provisioning/setup exceeded {osw_sandbox._PROVISION_TIMEOUT_S}s"
                ) from None

            sb = holder.get("sb")
            if sb is not None:
                sb_id = sb.id
                with state_lock:
                    active_owned_ids.add(sb_id)

            prov_s = holder.get("provision_seconds")
            setup_s = holder.get("setup_seconds")
            env = Env(
                port=None,
                browser=ctrl,
                setup_error=setup_err,
                provision_seconds=prov_s,
                setup_seconds=setup_s,
            )

            t_ne0 = time.monotonic()
            null_agent.run(task, env=env, out=out_dir)
            null_eval_s = round(time.monotonic() - t_ne0, 2)

            eval_path = out_dir / "eval.json"
            if eval_path.exists():
                ev = json.loads(eval_path.read_text())
                verdict = ev.get("verdict")
                score = ev.get("score")
                eval_reason = ev.get("reason")
        except Exception as e:
            err_msg = f"{type(e).__name__}: {e}"
            is_dns = ("NameResolutionError" in err_msg or "Failed to resolve" in err_msg)
            verdict = "INFRA_NO_VERDICT" if is_dns else "HARNESS_EXCEPTION"
            if is_dns:
                reason = f"NETWORK_DNS_OUTAGE: {err_msg[:120]}"
                with state_lock:
                    if not stop_reason_holder:
                        stop_reason_holder.append(reason)
                stop_event.set()
                append_manifest({"event": "STOP_NETWORK_DNS", "utc": utc_now(), "reason": reason})
                print(f"[O3-FULL] HARD STOP: {reason}", flush=True)
        finally:
            ex_prov.shutdown(wait=False)
            sb = holder.get("sb")
            t_td0 = time.monotonic()
            if sb is not None:
                sb_id = sb.id
                with state_lock:
                    active_owned_ids.add(sb_id)
                cleanup_status, delete_attempts, cleanup_detail = delete_and_verify(sb)
                with state_lock:
                    active_owned_ids.discard(sb_id)
                    if cleanup_status != "ABSENT_DELETED":
                        leaked_ids.add(sb_id)
            teardown_s = round(time.monotonic() - t_td0, 2)

        total_s = round(time.monotonic() - t_start, 2)
        est_usd = round((total_s / 3600.0) * DAYTONA_HOURLY_USD, 5)

        rec = {
            "event": "task_done",
            "task_id": tid,
            "app": meta["app"],
            "infeasible_flag": meta["infeasible_flag"],
            "in_E1_55": meta["in_E1_55"],
            "baseline_profile": meta["baseline_profile"],
            "started_at": started_at,
            "finished_at": utc_now(),
            "status": "COMPLETED" if err_msg is None else "ERROR",
            "sandbox_id": sb_id,
            "provision_seconds": prov_s,
            "setup_seconds": setup_s,
            "null_eval_seconds": null_eval_s,
            "teardown_seconds": teardown_s,
            "total_wall_seconds": total_s,
            "verdict": verdict,
            "score": score,
            "eval_reason": eval_reason,
            "setup_error": setup_err,
            "error": err_msg,
            "cleanup_status": cleanup_status,
            "delete_attempts": delete_attempts,
            "cleanup_detail": cleanup_detail,
            "est_daytona_usd": est_usd,
        }
        append_manifest(rec)

        # Leak guard check
        with state_lock:
            done_counter[0] += 1
            dc = done_counter[0]
            n_leaked = len(leaked_ids)
            owned_snapshot = set(active_owned_ids)

        if n_leaked > MAX_LEAKED_ACTIVE_ALLOWED:
            reason = f"LEAK_GUARD: {n_leaked} leaked sandboxes > {MAX_LEAKED_ACTIVE_ALLOWED} ({sorted(leaked_ids)})"
            with state_lock:
                if not stop_reason_holder:
                    stop_reason_holder.append(reason)
            stop_event.set()
            append_manifest({"event": "STOP_SANDBOX_LEAK", "utc": utc_now(), "reason": reason})
            print(f"[O3-FULL] HARD STOP: {reason}", flush=True)
        elif dc % 20 == 0:
            # Periodic global audit of unowned running sandboxes
            try:
                running_now = list_running_sandbox_ids()
                with state_lock:
                    # Conservative check: allow up to args.concurrency + 1 in-flight sandboxes
                    # (a sibling worker may be mid-provision before registering sb.id)
                    excess = len(running_now) - args.concurrency
                if excess > MAX_LEAKED_ACTIVE_ALLOWED:
                    reason = (
                        f"GLOBAL_RUNNING_GUARD: {len(running_now)} running sandboxes "
                        f"exceeds concurrency({args.concurrency}) + {MAX_LEAKED_ACTIVE_ALLOWED}: {running_now}"
                    )
                    with state_lock:
                        if not stop_reason_holder:
                            stop_reason_holder.append(reason)
                    stop_event.set()
                    append_manifest({"event": "STOP_SANDBOX_LEAK", "utc": utc_now(), "reason": reason})
                    print(f"[O3-FULL] HARD STOP: {reason}", flush=True)
            except Exception as e:
                print(f"[O3-FULL] Periodic audit warn: {e}", flush=True)

        if dc % 10 == 0 or verdict != "FAILURE" or cleanup_status != "ABSENT_DELETED":
            print(
                f"[O3-FULL] [{dc}/361] {tid[:8]} ({meta['app']}) verdict={verdict} "
                f"cleanup={cleanup_status}(att={delete_attempts}) wall={total_s}s leaked={n_leaked}",
                flush=True,
            )
        return rec

    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futs = [pool.submit(run_one, t, idx) for idx, t in enumerate(todo)]
        for f in as_completed(futs):
            _ = f.result()

    wall_elapsed = time.monotonic() - t_campaign_0
    # Final Daytona audit
    time.sleep(3.0)
    final_running = list_running_sandbox_ids()
    stop_reason = stop_reason_holder[0] if stop_reason_holder else None

    # Reload all latest task_done records (prefer COMPLETED over earlier ERROR)
    latest_by_id: dict[str, dict] = {}
    for line in MANIFEST_JSONL.read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("event") == "task_done":
            prev = latest_by_id.get(r["task_id"])
            if prev is None or prev.get("status") != "COMPLETED" or r.get("status") == "COMPLETED":
                latest_by_id[r["task_id"]] = r
    all_records = list(latest_by_id.values())

    write_report(all_records, wall_elapsed, final_running, stop_reason)
    append_manifest(
        {
            "event": "o3_end",
            "utc": utc_now(),
            "completed": len(all_records),
            "wall_elapsed_s": round(wall_elapsed, 1),
            "final_running": final_running,
            "stop_reason": stop_reason,
        }
    )
    print(
        f"[O3-FULL] Finished: completed={len(all_records)}/361 wall={wall_elapsed/60.0:.1f}m "
        f"final_running={len(final_running)} stop_reason={stop_reason}",
        flush=True,
    )
    return 11 if stop_reason else 0


if __name__ == "__main__":
    raise SystemExit(main())
