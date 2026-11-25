#!/usr/bin/env python3
"""Serial launcher for Screening Block 2 (tasks 16-30 x 2 arms = max 30 runs).

Stops immediately if:
- >= 3 uncomparable pairs occur in Block 2 (making >= 24/30 valid pairs unreachable)
- Economic gate: cum_api_usd + 2.50 > 65.00 OR cum_daytona_usd + 0.15 > 2.00
- Quota gate: allowed==False OR limit_reached==True OR 5h_used >= 90
- Technical defect: wrong image, harness_dirty==True, or blocking contamination
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import time
import urllib.request

from benchmarks.osworld.experiments.pilot_3arms.contamination_gate import classify_contamination

REPO_ROOT = pathlib.Path("/Users/lucavisconti/Thesis/agentic-qa")
SAMPLE_PATH = REPO_ROOT / "benchmarks/osworld/experiments/pilot_3arms/screening_sample_30.json"
MANIFEST_PATH = REPO_ROOT / "benchmarks/osworld/experiments/pilot_3arms/screening_block2_manifest.jsonl"
CODEX_HOME = "/Users/lucavisconti/.codex-gpt/chain1/.codex"
AUTH_JSON = pathlib.Path(CODEX_HOME) / "auth.json"
EXPECTED_IMAGE = (
    "ghcr.io/longobucco/osworld-ab@sha256:"
    "5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e"
)

ARM_DEFS = {
    "A0-pkgfix3": {
        "OSW_ASTRA_ARM": "",
        "OSW_ASTRA_SYSTEM_SUFFIX": "pkgfix3pilot",
        "system_name": "agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_official",
    },
    "Spec-Anchor": {
        "OSW_ASTRA_ARM": "spec_anchor",
        "OSW_ASTRA_SYSTEM_SUFFIX": "pkgfix3pilot",
        "system_name": "agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_specanchor_official",
    },
}

API_BUDGET_USD = 65.0
API_RESERVE_USD = 2.50
DAYTONA_BUDGET_USD = 2.0
DAYTONA_RESERVE_USD = 0.15
DAYTONA_USD_PER_SEC = 0.3317 / 3600.0
QUOTA_5H_STOP_PCT = 90
MAX_UNCOMPARABLE_BLOCK2 = 2


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def log_event(obj: dict) -> None:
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
    return controller_url.split("5000-", 1)[1].split(".", 1)[0]


def main() -> int:
    launcher_sha256 = hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()
    sample = json.loads(SAMPLE_PATH.read_text())
    block2_tasks = [t for t in sample["tasks"] if t["block"] == 2]
    assert len(block2_tasks) == 15

    cum_api_usd = 0.0
    cum_daytona_usd = 0.0
    run_idx = 0
    uncomparable_pairs = 0

    log_event({
        "event": "screening_block2_start",
        "utc": utc_now(),
        "total_planned": 30,
        "launcher_sha256": launcher_sha256,
    })

    for task in block2_tasks:
        q = probe_gpt1_quota()
        log_event({"event": "task_quota_probe", "sample_index": task["sample_index"], "task_id": task["task_id"], **q})
        if (not q["allowed"]) or q["limit_reached"] or (q["5h_used"] is not None and q["5h_used"] >= QUOTA_5H_STOP_PCT):
            log_event({"event": "STOP_QUOTA_GATE", "utc": utc_now(), "sample_index": task["sample_index"], "quota": q})
            return 2

        pair_valid = True
        for arm_label in task["arm_order"]:
            run_idx += 1
            if cum_api_usd + API_RESERVE_USD > API_BUDGET_USD or cum_daytona_usd + DAYTONA_RESERVE_USD > DAYTONA_BUDGET_USD:
                log_event({
                    "event": "STOP_BUDGET_GATE",
                    "utc": utc_now(),
                    "run_idx": run_idx,
                    "cum_api_usd": round(cum_api_usd, 6),
                    "cum_daytona_usd": round(cum_daytona_usd, 6),
                })
                return 3

            ad = ARM_DEFS[arm_label]
            sys_name = ad["system_name"]
            task_id = task["task_id"]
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
                })
                return 4

            r = json.loads(res_path.read_text())
            e = json.loads(eval_path.read_text()) if eval_path.exists() else {}
            prov = r.get("provenance", {})
            raw_cost = r.get("agent_estimated_api_cost_usd")
            api_cost = float(raw_cost) if raw_cost is not None else 0.0
            cum_api_usd += api_cost
            sb_id = extract_sandbox_id(prov.get("controller_url"))
            ev_cls = (r.get("infra_validity") or {}).get("evidence_class")
            verdict = e.get("verdict")
            is_valid = (ev_cls == "AGENT_EVIDENCE") and (verdict in ("SUCCESS", "FAILURE")) and (not r.get("contaminated") or classify_contamination(True, r.get("contamination_evidence"))["adjudication"] == "FALSE_POSITIVE")
            if not is_valid:
                pair_valid = False

            contam_adj = classify_contamination(bool(r.get("contaminated")), r.get("contamination_evidence"))
            rec = {
                "event": "episode_done",
                "utc": utc_now(),
                "run_idx": run_idx,
                "sample_index": task["sample_index"],
                "task_id": task_id,
                "app": task["app"],
                "arm": arm_label,
                "system_name": sys_name,
                "sandbox_id": sb_id,
                "verdict": verdict,
                "reward": e.get("reward"),
                "evidence_class": ev_cls,
                "contaminated": r.get("contaminated"),
                "contamination_adjudication": contam_adj,
                "harness_commit": prov.get("harness_commit"),
                "harness_dirty": prov.get("harness_dirty"),
                "image": prov.get("image"),
                "steps_used": r.get("agent_steps_used"),
                "wall_s": round(wall_s, 1),
                "api_cost_usd": round(api_cost, 6) if raw_cost is not None else None,
                "daytona_est_usd": round(daytona_est, 6),
                "cum_api_usd": round(cum_api_usd, 6),
                "cum_daytona_usd": round(cum_daytona_usd, 6),
            }
            log_event(rec)

            if prov.get("image") != EXPECTED_IMAGE or prov.get("harness_dirty") is True or contam_adj["should_block"]:
                log_event({"event": "STOP_TECHNICAL_DEFECT", "reason": "provenance_or_contamination", "utc": utc_now(), "record": rec})
                return 5

        if not pair_valid:
            uncomparable_pairs += 1
            if uncomparable_pairs > MAX_UNCOMPARABLE_BLOCK2:
                log_event({
                    "event": "STOP_INSUFFICIENT_COVERAGE",
                    "utc": utc_now(),
                    "uncomparable_pairs_block2": uncomparable_pairs,
                    "reason": "Block 1 had 11 valid pairs; >=3 uncomparable pairs in Block 2 makes >=24/30 unreachable.",
                })
                return 6

    log_event({"event": "screening_block2_complete", "utc": utc_now(), "total_completed": run_idx, "cum_api_usd": round(cum_api_usd, 6), "cum_daytona_usd": round(cum_daytona_usd, 6)})
    return 0


if __name__ == "__main__":
    sys.exit(main())
