#!/usr/bin/env python3
"""Serial launcher for Focused Screening (24 margin tasks x 2 arms = 48 base + up to 6 relaunches = max 54)."""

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
from benchmarks.osworld.experiments.pilot_3arms.focused_validity import classify_episode_validity

REPO_ROOT = pathlib.Path("/Users/lucavisconti/Thesis/agentic-qa")
SAMPLE_PATH = REPO_ROOT / "benchmarks/osworld/experiments/pilot_3arms/focused_screening_sample.json"
MANIFEST_PATH = REPO_ROOT / "benchmarks/osworld/experiments/pilot_3arms/focused_screening_manifest.jsonl"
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

API_BUDGET_USD = 115.0
API_RESERVE_USD = 2.50
DAYTONA_BUDGET_USD = 2.0
DAYTONA_RESERVE_USD = 0.15
DAYTONA_USD_PER_SEC = 0.3317 / 3600.0
QUOTA_5H_STOP_PCT = 90
MAX_TOTAL_ATTEMPTS = 54
MAX_RELAUNCHES = 6
MIN_VALID_PAIRS = 20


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
    tasks = sample["tasks"]
    assert len(tasks) == 24

    cum_api_usd = 0.0
    cum_daytona_usd = 0.0
    attempts = 0
    relaunches = 0
    uncomparable_pairs = 0
    prev_invalid_reason = None

    log_event({"event": "focused_screening_start", "utc": utc_now(), "launcher_sha256": launcher_sha256})

    for task in tasks:
        q = probe_gpt1_quota()
        log_event({"event": "task_quota_probe", "sample_index": task["sample_index"], "task_id": task["task_id"], **q})
        if (not q["allowed"]) or q["limit_reached"] or (q["5h_used"] is not None and q["5h_used"] >= QUOTA_5H_STOP_PCT):
            log_event({"event": "STOP_QUOTA_GATE", "utc": utc_now(), "quota": q})
            return 2

        pair_valid = True
        for arm_label in task["arm_order"]:
            for attempt_num in (1, 2):
                if attempt_num == 2 and relaunches >= MAX_RELAUNCHES:
                    break
                if attempts >= MAX_TOTAL_ATTEMPTS:
                    log_event({"event": "STOP_MAX_ATTEMPTS", "utc": utc_now(), "attempts": attempts})
                    return 3
                if cum_api_usd + API_RESERVE_USD > API_BUDGET_USD or cum_daytona_usd + DAYTONA_RESERVE_USD > DAYTONA_BUDGET_USD:
                    log_event({"event": "STOP_BUDGET_GATE", "utc": utc_now(), "cum_api_usd": cum_api_usd, "cum_daytona_usd": cum_daytona_usd})
                    return 3

                attempts += 1
                if attempt_num == 2:
                    relaunches += 1

                ad = ARM_DEFS[arm_label]
                sys_name = ad["system_name"]
                task_id = task["task_id"]
                env = os.environ.copy()
                env["CODEX_HOME"] = CODEX_HOME
                env["OSW_ASTRA_SYSTEM_SUFFIX"] = ad["OSW_ASTRA_SYSTEM_SUFFIX"]
                env["OSW_ASTRA_ARM"] = ad["OSW_ASTRA_ARM"]

                cmd = [str(REPO_ROOT / ".venv/bin/python"), "-m", "benchmarks.osworld.run", "--system", sys_name, "--ids", task_id, "--runs", str(attempt_num)]
                t0 = time.monotonic()
                proc = subprocess.run(cmd, cwd=str(REPO_ROOT), env=env, capture_output=True, text=True)
                wall_s = time.monotonic() - t0
                daytona_est = wall_s * DAYTONA_USD_PER_SEC
                cum_daytona_usd += daytona_est

                run_dir = REPO_ROOT / "benchmarks/osworld/results" / sys_name / task_id / f"run_{attempt_num}"
                res_path = run_dir / "result.json"
                eval_path = run_dir / "eval.json"

                if proc.returncode != 0 or not res_path.exists():
                    log_event({"event": "STOP_TECHNICAL_DEFECT", "utc": utc_now(), "task_id": task_id, "arm": arm_label, "rc": proc.returncode})
                    return 4

                r = json.loads(res_path.read_text())
                e = json.loads(eval_path.read_text()) if eval_path.exists() else {}
                prov = r.get("provenance", {})
                raw_cost = r.get("agent_estimated_api_cost_usd")
                api_cost = float(raw_cost) if raw_cost is not None else 0.0
                cum_api_usd += api_cost

                ev_cls = (r.get("infra_validity") or {}).get("evidence_class")
                verdict = e.get("verdict")
                is_valid, val_reason = classify_episode_validity(ev_cls, verdict, e.get("reason"), r.get("agent_returncode"))
                contam_adj = classify_contamination(bool(r.get("contaminated")), r.get("contamination_evidence"))

                rec = {
                    "event": "episode_done",
                    "utc": utc_now(),
                    "attempt_idx": attempts,
                    "attempt_num": attempt_num,
                    "sample_index": task["sample_index"],
                    "task_id": task_id,
                    "app": task["app"],
                    "stratum": task["stratum"],
                    "arm": arm_label,
                    "sandbox_id": extract_sandbox_id(prov.get("controller_url")),
                    "verdict": verdict,
                    "reward": e.get("reward"),
                    "evidence_class": ev_cls,
                    "is_valid": is_valid,
                    "validity_reason": val_reason,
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
                    log_event({"event": "STOP_TECHNICAL_DEFECT", "utc": utc_now(), "record": rec})
                    return 5

                if is_valid:
                    prev_invalid_reason = None
                    break
                else:
                    if prev_invalid_reason == val_reason:
                        log_event({"event": "STOP_CONSECUTIVE_INVALIDS", "utc": utc_now(), "reason": val_reason})
                        return 7
                    prev_invalid_reason = val_reason
                    if attempt_num == 2 or relaunches >= MAX_RELAUNCHES:
                        pair_valid = False
                        break

        if not pair_valid:
            uncomparable_pairs += 1
            if 24 - uncomparable_pairs < MIN_VALID_PAIRS:
                log_event({"event": "STOP_INSUFFICIENT_COVERAGE", "utc": utc_now(), "uncomparable_pairs": uncomparable_pairs})
                return 6

    log_event({"event": "focused_screening_complete", "utc": utc_now(), "attempts": attempts, "cum_api_usd": round(cum_api_usd, 6), "cum_daytona_usd": round(cum_daytona_usd, 6)})
    return 0


if __name__ == "__main__":
    sys.exit(main())
