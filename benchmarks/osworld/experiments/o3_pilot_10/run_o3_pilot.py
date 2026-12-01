#!/usr/bin/env python3
"""
O3 No-Model Pilot (10 stratified non-E1 tasks, 1 Daytona sandbox, serial).

Uses the official OSWorld environment (`osworld_environment`) and official
`null_agent.run` (zero LLM calls, zero model quota, exact official lifecycle:
provision -> setup -> 60s settle -> DONE -> 20s pre-eval -> official scoring ->
teardown) on the pinned `pkgfix3` image digest.

Measures per task:
  - provision_seconds
  - setup_seconds
  - null_eval_seconds (60s settle + 20s pre-eval + official scoring)
  - teardown_seconds
  - total_wall_seconds
  - verdict / score / setup_error
  - Daytona sandbox cleanup verification (ABSENT_DELETED)
  - Estimated Daytona VM cost ($0.3317/h for 4 vCPU / 8 GB RAM / 10 GB disk)
"""
from __future__ import annotations

import csv
import json
import os
import random
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT))

# Pin official pkgfix3 image digest and dedicated null-agent suffix BEFORE importing config
PINNED_IMAGE = (
    "ghcr.io/longobucco/osworld-ab@"
    "sha256:5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e"
)
os.environ.setdefault("OSW_IMAGE", PINNED_IMAGE)
os.environ.setdefault("OSW_SYSTEM_SUFFIX", "pkgfix3c")
os.environ.setdefault("OSW_ALLOW_HOST_CONCURRENCY", "1")

from benchmarks.osworld import config, tasks as osw_tasks
from benchmarks.osworld.env import sandbox as osw_sandbox
from benchmarks.osworld.runners import null_agent

EXP_DIR = Path(__file__).resolve().parent
EXPOSURE_CSV = (
    REPO_ROOT
    / "benchmarks/osworld/experiments/consolidation_20261126/exposure_registry_361.csv"
)
TASKS_JSON = EXP_DIR / "o3_pilot_tasks_10.json"
MANIFEST_JSONL = EXP_DIR / "o3_pilot_manifest.jsonl"
REPORT_MD = EXP_DIR / "O3_PILOT_REPORT.md"

SEED = 20261201
DAYTONA_HOURLY_USD = 0.3317  # 4 vCPU, 8 GB RAM, 10 GB disk


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def select_stratified_10() -> list[dict]:
    """Deterministically select 10 non-E1 tasks (1 per top-10 app bucket)."""
    if TASKS_JSON.exists():
        return json.loads(TASKS_JSON.read_text())

    with EXPOSURE_CSV.open() as f:
        rows = [r for r in csv.DictReader(f) if r["in_E1_55"] == "0"]

    by_app: dict[str, list[dict]] = {}
    for r in rows:
        by_app.setdefault(r["app"], []).append(r)

    # Top 10 app strata by non-E1 pool size (deterministic tie-break by app name)
    top10_apps = sorted(by_app.keys(), key=lambda a: (-len(by_app[a]), a))[:10]
    rng = random.Random(SEED)
    selected = []
    for app in top10_apps:
        candidates = sorted(by_app[app], key=lambda r: r["task_id"])
        pick = rng.choice(candidates)
        selected.append(
            {
                "task_id": pick["task_id"],
                "app": app,
                "infeasible_flag": int(pick["infeasible_flag"]),
                "baseline_profile": pick["baseline_profile"],
                "in_E1_55": int(pick["in_E1_55"]),
            }
        )

    TASKS_JSON.write_text(json.dumps(selected, indent=2) + "\n")
    return selected


def audit_sandboxes() -> tuple[int, set[str], list[str]]:
    """Query Daytona API: return (running_count, all_ids, running_details)."""
    try:
        client = osw_sandbox._client()
        sbs = list(client.list())
        all_ids = {s.id for s in sbs}
        running = [
            f"{s.id}:{getattr(s, 'state', '?')}"
            for s in sbs
            if "STARTED" in str(getattr(s, "state", "")).upper()
            or "RUNNING" in str(getattr(s, "state", "")).upper()
            or "STARTING" in str(getattr(s, "state", "")).upper()
        ]
        return len(running), all_ids, running
    except Exception as e:
        return -1, set(), [f"AUDIT_ERROR: {e}"]


def load_completed_ids() -> set[str]:
    done = set()
    if MANIFEST_JSONL.exists():
        for line in MANIFEST_JSONL.read_text().splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            if rec.get("status") == "COMPLETED":
                done.add(rec["task_id"])
    return done


def write_report(records: list[dict]) -> None:
    n = len(records)
    if n == 0:
        return

    prov = [r["provision_seconds"] for r in records if r["provision_seconds"] is not None]
    setup = [r["setup_seconds"] for r in records if r["setup_seconds"] is not None]
    neval = [r["null_eval_seconds"] for r in records if r["null_eval_seconds"] is not None]
    teard = [r["teardown_seconds"] for r in records if r["teardown_seconds"] is not None]
    walls = [r["total_wall_seconds"] for r in records]
    costs = [r["est_daytona_usd"] for r in records]

    verdicts: dict[str, int] = {}
    for r in records:
        v = r.get("verdict") or "UNKNOWN"
        verdicts[v] = verdicts.get(v, 0) + 1

    clean_count = sum(1 for r in records if r.get("post_active_sandboxes") == 0)
    mean_wall = statistics.mean(walls)
    med_wall = statistics.median(walls)
    total_wall_h = sum(walls) / 3600.0
    total_usd = sum(costs)

    # Projections for full O3 (361 tasks)
    full_serial_h = (mean_wall * 361) / 3600.0
    full_c4_h = full_serial_h / 4.0
    full_c6_h = full_serial_h / 6.0
    full_usd = full_serial_h * DAYTONA_HOURLY_USD

    lines = [
        "# O3 No-Model Pilot Report (10 Stratified Non-E1 Tasks)",
        "",
        f"- **Generated (UTC)**: `{utc_now()}`",
        f"- **Image**: `{PINNED_IMAGE}`",
        f"- **System tree**: `{config.NULL_SYSTEM_NAME}` (zero LLM calls, zero model quota)",
        f"- **Stratification**: 10 non-E1 tasks (1 per top-10 app bucket, `seed={SEED}`, `0` E1 overlap)",
        f"- **Concurrency**: `1` Daytona sandbox (serial), executed while Block B was paused",
        "",
        "## 1. Summary Metrics",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Tasks completed | `{n}/10` |",
        f"| Verdicts breakdown | `{json.dumps(verdicts, sort_keys=True)}` |",
        f"| Sandbox cleanup verified (`ABSENT_DELETED`) | `{clean_count}/{n}` |",
        f"| Provision time (mean / median / max) | `{statistics.mean(prov):.1f}s` / `{statistics.median(prov):.1f}s` / `{max(prov):.1f}s` |" if prov else "| Provision time | N/A |",
        f"| Setup time (mean / median / max) | `{statistics.mean(setup):.1f}s` / `{statistics.median(setup):.1f}s` / `{max(setup):.1f}s` |" if setup else "| Setup time | N/A |",
        f"| Null-agent + scoring time (mean / median) | `{statistics.mean(neval):.1f}s` / `{statistics.median(neval):.1f}s` |" if neval else "| Null-agent + scoring time | N/A |",
        f"| Teardown time (mean / median / max) | `{statistics.mean(teard):.2f}s` / `{statistics.median(teard):.2f}s` / `{max(teard):.2f}s` |" if teard else "| Teardown time | N/A |",
        f"| Total wall time per task (mean / median / max) | `{mean_wall:.1f}s` / `{med_wall:.1f}s` / `{max(walls):.1f}s` |",
        f"| Pilot total wall time | `{sum(walls)/60.0:.2f} min` (`{total_wall_h:.3f} h`) |",
        f"| Estimated Daytona cost (`$0.3317/h`) | `${total_usd:.4f}` |",
        "",
        "## 2. Full O3 (361 Tasks) Extrapolation & Sustainable Concurrency",
        "",
        f"- **Estimated total VM-hours (361 tasks)**: `{full_serial_h:.2f} VM-h` (projected Daytona cost: `~${full_usd:.2f}`).",
        f"- **Wall-clock time at `c=1` (serial)**: `{full_serial_h:.2f} h`.",
        f"- **Wall-clock time at `c=4` sandboxes**: `{full_c4_h:.2f} h` (safe ceiling alongside 1 serial Block B sandbox = 5 total sandboxes).",
        f"- **Wall-clock time at `c=6` sandboxes**: `{full_c6_h:.2f} h` (if run standalone with no other campaign active).",
        "- **Cleanup reliability**: "
        + ("100% clean teardown (`0` leaked sandboxes across all 10 tasks)." if clean_count == n else f"WARNING: `{n - clean_count}` task(s) had residual active sandboxes!"),
        "",
        "## 3. Per-Task Results",
        "",
        "| # | Task ID | App | Infeasible | Provision (s) | Setup (s) | Null+Eval (s) | Teardown (s) | Total (s) | Verdict | Score | Active SBs | Est USD |",
        "|---:|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|",
    ]

    for i, r in enumerate(records, 1):
        ps = f"{r['provision_seconds']:.1f}" if r["provision_seconds"] is not None else "N/A"
        ss = f"{r['setup_seconds']:.1f}" if r["setup_seconds"] is not None else "N/A"
        ns = f"{r['null_eval_seconds']:.1f}" if r["null_eval_seconds"] is not None else "N/A"
        ts = f"{r['teardown_seconds']:.2f}" if r["teardown_seconds"] is not None else "N/A"
        sc = f"{r['score']}" if r["score"] is not None else "N/A"
        lines.append(
            f"| {i} | `{r['task_id'][:8]}` | `{r['app']}` | {r['infeasible_flag']} | {ps} | {ss} | {ns} | {ts} | "
            f"{r['total_wall_seconds']:.1f} | `{r['verdict']}` | {sc} | {r['post_active_sandboxes']} | `${r['est_daytona_usd']:.4f}` |"
        )

    lines.append("")
    REPORT_MD.write_text("\n".join(lines) + "\n")


def main() -> int:
    selected = select_stratified_10()
    all_tasks = {t["id"]: t for t in osw_tasks.load_tasks()}
    done_ids = load_completed_ids()

    print(f"[O3-PILOT] System: {config.NULL_SYSTEM_NAME}")
    print(f"[O3-PILOT] Image:  {config.IMAGE}")
    print(f"[O3-PILOT] Tasks:  {len(selected)} (already done: {len(done_ids)})")

    pre_run_cnt, baseline_ids, pre_running = audit_sandboxes()
    print(f"[O3-PILOT] Pre-flight running sandboxes: {pre_run_cnt} (historical stopped/archived={len(baseline_ids)}) {pre_running}")
    if pre_run_cnt != 0:
        print("[O3-PILOT] ERROR: running sandboxes present (or audit failed) before start; aborting.", file=sys.stderr)
        return 2

    records: list[dict] = []
    if MANIFEST_JSONL.exists():
        for line in MANIFEST_JSONL.read_text().splitlines():
            if line.strip():
                records.append(json.loads(line))

    for idx, meta in enumerate(selected, 1):
        tid = meta["task_id"]
        if tid in done_ids:
            print(f"[O3-PILOT] [{idx}/10] Skipping already completed {tid[:8]} ({meta['app']})")
            continue

        task = all_tasks[tid]
        out_dir = config.RESULTS_DIR / config.NULL_SYSTEM_NAME / tid / "run_1"
        out_dir.mkdir(parents=True, exist_ok=True)

        print(f"[O3-PILOT] [{idx}/10] Starting {tid[:8]} ({meta['app']}, infeasible={meta['infeasible_flag']}) ...", flush=True)
        t_start = time.monotonic()
        started_at = utc_now()

        prov_s = None
        setup_s = None
        null_eval_s = None
        teardown_s = None
        setup_err = None
        verdict = None
        score = None
        err_msg = None

        cm = osw_sandbox.osworld_environment(task)
        try:
            env = cm.__enter__()
            prov_s = env.provision_seconds
            setup_s = env.setup_seconds
            setup_err = env.setup_error

            t_ne0 = time.monotonic()
            null_agent.run(task, env=env, out=out_dir)
            null_eval_s = round(time.monotonic() - t_ne0, 2)

            eval_path = out_dir / "eval.json"
            if eval_path.exists():
                ev = json.loads(eval_path.read_text())
                verdict = ev.get("verdict")
                score = ev.get("score")
        except Exception as e:
            err_msg = f"{type(e).__name__}: {e}"
            verdict = "HARNESS_EXCEPTION"
        finally:
            t_td0 = time.monotonic()
            try:
                cm.__exit__(None, None, None)
            except Exception as e:
                err_msg = (err_msg + "; " if err_msg else "") + f"teardown: {e}"
            teardown_s = round(time.monotonic() - t_td0, 2)

        total_s = round(time.monotonic() - t_start, 2)
        post_run_cnt, post_ids, post_running = audit_sandboxes()
        leaked_ids = sorted(post_ids - baseline_ids) if post_run_cnt >= 0 else ["AUDIT_ERROR"]
        post_cnt = post_run_cnt + len(leaked_ids) if post_run_cnt >= 0 else -1
        post_list = post_running + [f"LEAKED:{lid}" for lid in leaked_ids]
        est_usd = round((total_s / 3600.0) * DAYTONA_HOURLY_USD, 5)

        rec = {
            "index": idx,
            "task_id": tid,
            "app": meta["app"],
            "infeasible_flag": meta["infeasible_flag"],
            "baseline_profile": meta["baseline_profile"],
            "started_at": started_at,
            "finished_at": utc_now(),
            "status": "COMPLETED" if err_msg is None else "ERROR",
            "provision_seconds": prov_s,
            "setup_seconds": setup_s,
            "null_eval_seconds": null_eval_s,
            "teardown_seconds": teardown_s,
            "total_wall_seconds": total_s,
            "verdict": verdict,
            "score": score,
            "setup_error": setup_err,
            "error": err_msg,
            "post_active_sandboxes": post_cnt,
            "post_active_list": post_list,
            "est_daytona_usd": est_usd,
        }
        with MANIFEST_JSONL.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        records.append(rec)

        print(
            f"[O3-PILOT] [{idx}/10] Done {tid[:8]}: verdict={verdict} score={score} "
            f"prov={prov_s}s setup={setup_s}s eval={null_eval_s}s td={teardown_s}s "
            f"total={total_s}s active_sbs={post_cnt} est=${est_usd:.4f}",
            flush=True,
        )

    write_report(records)
    print(f"[O3-PILOT] All done. Report written to {REPORT_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
