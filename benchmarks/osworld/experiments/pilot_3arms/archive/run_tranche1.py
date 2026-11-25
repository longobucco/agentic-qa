#!/usr/bin/env python3
"""Serial driver for Pilot 3-Arms Tranche 1 (24 runs = 8 tasks x 1 rep x 3 arms).

Enforces:
- Balanced task-grouped serial order from tranche1_schedule.json
- Read-only wham/usage quota gate before each task block (every 3 runs)
- Economic admission gate before every episode:
    cum_api_usd + 2.50 <= 45.00 AND cum_daytona_usd + 0.15 <= 2.00
- Zero automatic retries
- Immediate stop on substantial technical defect (wrong image, harness_dirty, contamination, crash)
"""

from __future__ import annotations

import datetime
import json
import os
import pathlib
import subprocess
import sys
import time
import urllib.request

REPO_ROOT = pathlib.Path("/Users/lucavisconti/Thesis/agentic-qa")
SCHEDULE_PATH = REPO_ROOT / "benchmarks/osworld/experiments/pilot_3arms/tranche1_schedule.json"
MANIFEST_PATH = pathlib.Path(
    "/Users/lucavisconti/.gemini/antigravity/brain/f4c451ec-d541-4bf3-9dac-c0501e67e835/scratch/tranche1_live_manifest.jsonl"
)
CODEX_HOME = "/Users/lucavisconti/.codex-gpt/chain1/.codex"
AUTH_JSON = pathlib.Path(CODEX_HOME) / "auth.json"
EXPECTED_IMAGE = (
    "ghcr.io/longobucco/osworld-ab@sha256:"
    "5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e"
)

API_BUDGET_USD = 45.0
API_RESERVE_USD = 2.50
DAYTONA_BUDGET_USD = 2.0
DAYTONA_RESERVE_USD = 0.15
DAYTONA_USD_PER_SEC = 0.3317 / 3600.0
QUOTA_5H_STOP_PCT = 90


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def log_event(obj: dict) -> None:
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    with MANIFEST_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    print(json.dumps(obj, ensure_ascii=False), flush=True)


def probe_gpt1_quota() -> dict:
    tok = json.loads(AUTH_JSON.read_text())["tokens"]["access_token"]
    req = urllib.request.Request(
        "https://chatgpt.com/backend-api/wham/usage",
        headers={"Authorization": f"Bearer {tok}", "User-Agent": "codex-cli/0.153.4"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        d = json.loads(resp.read().decode())
    rl = d.get("rate_limit", {})
    pw = rl.get("primary_window") or {}
    sw = rl.get("secondary_window") or {}
    return {
        "utc": utc_now(),
        "account": "gpt1",
        "plan": d.get("plan_type"),
        "allowed": rl.get("allowed"),
        "limit_reached": rl.get("limit_reached"),
        "5h_used": pw.get("used_percent"),
        "reset_at": pw.get("reset_at"),
        "week_used": sw.get("used_percent"),
    }


def extract_sandbox_id(controller_url: str | None) -> str | None:
    if not controller_url or "5000-" not in controller_url:
        return None
    part = controller_url.split("5000-", 1)[1]
    return part.split(".", 1)[0]


def main() -> int:
    schedule = json.loads(SCHEDULE_PATH.read_text())
    arm_defs = schedule["arm_definitions"]
    cum_api_usd = 0.0
    cum_daytona_usd = 0.0
    run_idx = 0

    log_event({"event": "tranche1_start", "utc": utc_now(), "total_planned": schedule["total_runs"]})

    for block in schedule["blocks"]:
        q = probe_gpt1_quota()
        log_event({"event": "block_quota_probe", "block_index": block["block_index"], "task_id": block["task_id"], **q})
        if (not q["allowed"]) or q["limit_reached"] or (q["5h_used"] is not None and q["5h_used"] >= QUOTA_5H_STOP_PCT):
            log_event({"event": "STOP_QUOTA_GATE", "utc": utc_now(), "block_index": block["block_index"], "quota": q})
            return 2

        for arm_label in block["arm_order"]:
            run_idx += 1
            if cum_api_usd + API_RESERVE_USD > API_BUDGET_USD or cum_daytona_usd + DAYTONA_RESERVE_USD > DAYTONA_BUDGET_USD:
                log_event({
                    "event": "STOP_BUDGET_GATE",
                    "utc": utc_now(),
                    "run_idx": run_idx,
                    "cum_api_usd": round(cum_api_usd, 4),
                    "cum_daytona_usd": round(cum_daytona_usd, 4),
                })
                return 3

            ad = arm_defs[arm_label]
            sys_name = ad["system_name"]
            task_id = block["task_id"]
            env = os.environ.copy()
            env["CODEX_HOME"] = CODEX_HOME
            env["OSW_ASTRA_SYSTEM_SUFFIX"] = ad["OSW_ASTRA_SYSTEM_SUFFIX"]
            env["OSW_ASTRA_ARM"] = ad["OSW_ASTRA_ARM"]

            cmd = [
                str(REPO_ROOT / ".venv/bin/python"),
                "-m",
                "benchmarks.osworld.run",
                "--system",
                sys_name,
                "--ids",
                task_id,
                "--runs",
                "1",
            ]
            t0 = time.monotonic()
            proc = subprocess.run(cmd, cwd=str(REPO_ROOT), env=env, capture_output=True, text=True)
            wall_s = time.monotonic() - t0
            daytona_est = wall_s * DAYTONA_USD_PER_SEC
            cum_daytona_usd += daytona_est

            run_dir = REPO_ROOT / "benchmarks/osworld/results" / sys_name / task_id / "run_1"
            res_path = run_dir / "result.json"
            eval_path = run_dir / "eval.json"

            if proc.returncode != 0 or not res_path.exists():
                log_event({
                    "event": "STOP_TECHNICAL_DEFECT",
                    "reason": "nonzero_exit_or_missing_result",
                    "utc": utc_now(),
                    "run_idx": run_idx,
                    "task_id": task_id,
                    "arm": arm_label,
                    "returncode": proc.returncode,
                    "stderr_tail": proc.stderr[-800:],
                    "stdout_tail": proc.stdout[-800:],
                })
                return 4

            r = json.loads(res_path.read_text())
            e = json.loads(eval_path.read_text()) if eval_path.exists() else {}
            prov = r.get("provenance", {})
            api_cost = float(r.get("agent_estimated_api_cost_usd") or 0.0)
            cum_api_usd += api_cost
            sb_id = extract_sandbox_id(prov.get("controller_url"))

            rec = {
                "event": "episode_done",
                "utc": utc_now(),
                "run_idx": run_idx,
                "block_index": block["block_index"],
                "group": block["group"],
                "role": block["role"],
                "task_id": task_id,
                "arm": arm_label,
                "system_name": sys_name,
                "sandbox_id": sb_id,
                "verdict": e.get("verdict"),
                "reward": e.get("reward"),
                "evidence_class": (r.get("infra_validity") or {}).get("evidence_class"),
                "contaminated": r.get("contaminated"),
                "harness_commit": prov.get("harness_commit"),
                "harness_dirty": prov.get("harness_dirty"),
                "image": prov.get("image"),
                "steps_used": r.get("agent_steps_used"),
                "tool_calls": r.get("agent_tool_calls"),
                "wall_s": round(wall_s, 1),
                "api_cost_usd": round(api_cost, 4),
                "daytona_est_usd": round(daytona_est, 4),
                "cum_api_usd": round(cum_api_usd, 4),
                "cum_daytona_usd": round(cum_daytona_usd, 4),
            }
            log_event(rec)

            # Check for substantial technical defect
            if prov.get("image") != EXPECTED_IMAGE or prov.get("harness_dirty") is True or r.get("contaminated") is True:
                log_event({
                    "event": "STOP_TECHNICAL_DEFECT",
                    "reason": "provenance_or_contamination_violation",
                    "utc": utc_now(),
                    "record": rec,
                })
                return 5

    log_event({
        "event": "tranche1_complete",
        "utc": utc_now(),
        "total_completed": run_idx,
        "cum_api_usd": round(cum_api_usd, 4),
        "cum_daytona_usd": round(cum_daytona_usd, 4),
    })
    return 0


if __name__ == "__main__":
    sys.exit(main())
