#!/usr/bin/env python3
"""
Post-Hoc Exploratory Symmetric Reruns for E1 Recovery Tasks:
  - a097acff-6266-4291-9fbd-137af7ecd439 (libreoffice_impress)
  - f7dfbef3-7697-431c-883a-db8583a4e4f9 (libreoffice_writer)

STRICTLY EXPLORATORY POST-HOC:
  - Does NOT replace, alter, or pool with the primary E1 confirmation outcome (55/55).
  - Uses the exact frozen E1 worktree/package (0f2dd5d, pkgfix3c, A0-clean-H1 sha256=22583400...)
    without modifying any frozen E1 protocol or manifest file.
  - Serial execution: 1 run at a time, 5+5 runs per task (20 base runs total, tagged
    posthoc_exploratory=true, slots run_2..run_6).
  - Hard limits:
      * gpt1 only, STOP if residual_pct < 69.0%
      * Hard deadline STOP: 2026-12-06 18:00:00 CET (2026-12-06T17:00:00Z)
      * Same 429 burst stop (2 consec or >=3/10), 60/120/300s cooldown, max 6 infra relaunches,
        and standing type-batch contamination adjudication rule.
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
from collections import deque

WORKTREE_ROOT = pathlib.Path("/Users/lucavisconti/Thesis/agentic-qa-e1-wt")
sys.path.insert(0, str(WORKTREE_ROOT))

from benchmarks.osworld.arms import A0_CLEAN_H1_CARD
from benchmarks.osworld.experiments.h1_noharm_48.run_h1_noharm import adjudicate_contamination_amended
from benchmarks.osworld.experiments.pilot_3arms.focused_validity import classify_episode_validity

EXP_DIR = pathlib.Path(__file__).resolve().parent
MANIFEST_PATH = EXP_DIR / "e1_posthoc_symmetric_manifest.jsonl"
QUOTA_REGISTER = EXP_DIR / "e1_posthoc_symmetric_quota_register.jsonl"
SUMMARY_JSON = EXP_DIR / "e1_posthoc_symmetric_summary.json"
CODEX_HOME = pathlib.Path.home() / ".codex-gpt/chain1/.codex"
AUTH_JSON = CODEX_HOME / "auth.json"

TASKS = [
    "a097acff-6266-4291-9fbd-137af7ecd439",
    "f7dfbef3-7697-431c-883a-db8583a4e4f9",
]
N_REPS = 5
EXPECTED_IMAGE = (
    "ghcr.io/longobucco/osworld-ab@sha256:"
    "5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e"
)
EXPECTED_H1_SHA256 = hashlib.sha256(A0_CLEAN_H1_CARD.encode("utf-8")).hexdigest()
ARMS_PY_SHA256 = hashlib.sha256((WORKTREE_ROOT / "benchmarks/osworld/arms.py").read_bytes()).hexdigest()
TREE_SUFFIX = "pkgfix3c"

MIN_RESIDUAL_PCT = 69.0
DEADLINE_UTC = datetime.datetime(2026, 12, 6, 17, 0, 0, tzinfo=datetime.timezone.utc)  # 2026-12-06 18:00 CET
MAX_RELAUNCHES = 6
COOLDOWN_429_STEPS_S = (60, 120, 300)


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def append_jsonl(path: pathlib.Path, obj: dict) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def probe_gpt1_quota(context: str) -> dict:
    tok = json.loads(AUTH_JSON.read_text(encoding="utf-8"))["tokens"]["access_token"]
    req = urllib.request.Request(
        "https://chatgpt.com/backend-api/wham/usage",
        headers={"Authorization": f"Bearer {tok}", "User-Agent": "codex-cli/0.153.4"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    rl = data.get("rate_limit", {})
    pw = rl.get("primary_window") or {}
    used = pw.get("used_percent")
    residual = (100.0 - float(used)) if used is not None else 0.0
    rec = {
        "event": "quota_probe",
        "posthoc_exploratory": True,
        "context": context,
        "utc": utc_now(),
        "account": "gpt1",
        "used_pct": used,
        "residual_pct": residual,
        "reset_at": pw.get("reset_at"),
    }
    append_jsonl(QUOTA_REGISTER, rec)
    return rec


def run_one(task_id: str, rep_idx: int, arm_label: str, slot_num: int, is_relaunch: bool) -> tuple[bool, dict]:
    is_h1 = arm_label == "A0-clean-H1"
    sys_name = (
        f"agent_computer_gpt6astra_max_codex01534_{TREE_SUFFIX}_a0cleanh1_official"
        if is_h1
        else f"agent_computer_gpt6astra_max_codex01534_{TREE_SUFFIX}_official"
    )
    run_dir = WORKTREE_ROOT / "benchmarks/osworld/results" / sys_name / task_id / f"run_{slot_num}"

    env = os.environ.copy()
    env["CODEX_HOME"] = str(CODEX_HOME)
    env["OSW_ASTRA_SYSTEM_SUFFIX"] = TREE_SUFFIX
    env["OSW_ASTRA_ARM"] = "a0_clean_h1" if is_h1 else ""

    cmd = [
        str(WORKTREE_ROOT / ".venv/bin/python"),
        "-m",
        "benchmarks.osworld.run",
        "--system",
        sys_name,
        "--ids",
        task_id,
        "--runs",
        str(slot_num),
    ]
    t0 = time.monotonic()
    proc = subprocess.run(cmd, cwd=str(WORKTREE_ROOT), env=env, capture_output=True, text=True)
    wall_s = round(time.monotonic() - t0, 2)

    ev_path = run_dir / "eval.json"
    res_path = run_dir / "result.json"
    ev = json.loads(ev_path.read_text(encoding="utf-8")) if ev_path.exists() else {}
    res = json.loads(res_path.read_text(encoding="utf-8")) if res_path.exists() else {}
    prov = res.get("provenance") or {}
    verdict = ev.get("verdict")
    is_429 = False
    err_txt = ""
    for fn in ("codex_stderr.txt", "agent_output.txt"):
        p = run_dir / fn
        if p.exists():
            err_txt += p.read_text(encoding="utf-8", errors="ignore")
    if "429" in err_txt or "rate limit" in err_txt.lower() or "too many requests" in err_txt.lower():
        if verdict is None:
            is_429 = True

    dirty = bool(prov.get("harness_dirty", False))
    img_ok = prov.get("image") == EXPECTED_IMAGE
    ev_cls = (res.get("infra_validity") or {}).get("evidence_class")
    is_valid, val_reason = classify_episode_validity(ev_cls, verdict, ev.get("reason"), res.get("agent_returncode"))
    if verdict not in ("SUCCESS", "FAILURE"):
        is_valid = False
    contam_adj = adjudicate_contamination_amended(bool(res.get("contaminated")), res.get("contamination_evidence"))

    rec = {
        "event": "episode_done",
        "posthoc_exploratory": True,
        "utc": utc_now(),
        "task_id": task_id,
        "rep_index": rep_idx,
        "arm": arm_label,
        "slot_num": slot_num,
        "is_relaunch": is_relaunch,
        "verdict": verdict,
        "is_valid": is_valid,
        "validity_reason": val_reason,
        "is_429": is_429,
        "is_tool_surface_violation": "tool surface violation" in str(ev.get("reason") or "").lower(),
        "contaminated": bool(res.get("contaminated")),
        "contamination_adjudication": contam_adj,
        "steps_used": res.get("agent_steps_used"),
        "answer": res.get("answer"),
        "wall_s": wall_s,
        "harness_commit": prov.get("harness_commit"),
        "harness_dirty": dirty,
        "image_ok": img_ok,
        "rc": proc.returncode,
    }
    append_jsonl(MANIFEST_PATH, rec)
    print(json.dumps(rec), flush=True)
    infra_ok = (not dirty) and img_ok and is_valid
    return infra_ok, rec


def main() -> int:
    append_jsonl(
        MANIFEST_PATH,
        {
            "event": "posthoc_symmetric_start",
            "posthoc_exploratory": True,
            "utc": utc_now(),
            "tasks": TASKS,
            "n_reps_per_arm": N_REPS,
            "worktree": str(WORKTREE_ROOT),
            "arms_py_sha256": ARMS_PY_SHA256,
            "expected_h1_sha256": EXPECTED_H1_SHA256,
            "expected_image": EXPECTED_IMAGE,
            "min_residual_pct": MIN_RESIDUAL_PCT,
            "deadline_utc": DEADLINE_UTC.isoformat(),
        },
    )

    relaunches = 0
    consec_429 = 0
    win10 = deque(maxlen=10)
    summary_tasks = {t: {"A0-pkgfix3": [], "A0-clean-H1": []} for t in TASKS}

    for tidx, tid in enumerate(TASKS):
        next_slot = {"A0-pkgfix3": 2, "A0-clean-H1": 2}
        for rep in range(1, N_REPS + 1):
            order = ("A0-pkgfix3", "A0-clean-H1") if (rep + tidx) % 2 == 1 else ("A0-clean-H1", "A0-pkgfix3")
            for arm in order:
                if datetime.datetime.now(datetime.timezone.utc) >= DEADLINE_UTC:
                    append_jsonl(MANIFEST_PATH, {"event": "STOP_DEADLINE", "utc": utc_now()})
                    return 3
                q = probe_gpt1_quota(f"{tid[:8]}_rep{rep}_{arm}")
                if q["residual_pct"] < MIN_RESIDUAL_PCT:
                    append_jsonl(MANIFEST_PATH, {"event": "STOP_QUOTA_LIMIT", "utc": utc_now(), "residual_pct": q["residual_pct"]})
                    return 2
                done_arm = False
                for attempt in (1, 2):
                    is_rel = attempt == 2
                    if is_rel:
                        if relaunches >= MAX_RELAUNCHES:
                            break
                        relaunches += 1
                    slot = next_slot[arm]
                    next_slot[arm] += 1
                    ok, rec = run_one(tid, rep, arm, slot, is_rel)
                    if rec["harness_dirty"] or not rec["image_ok"]:
                        append_jsonl(MANIFEST_PATH, {"event": "STOP_INFRA_DEFECT", "utc": utc_now(), "rec": rec})
                        return 4
                    if rec["is_429"]:
                        consec_429 += 1
                        win10.append(1)
                        if consec_429 >= 2 or sum(win10) >= 3:
                            append_jsonl(MANIFEST_PATH, {"event": "STOP_429_BURST", "utc": utc_now()})
                            return 9
                        cd = COOLDOWN_429_STEPS_S[min(consec_429 - 1, len(COOLDOWN_429_STEPS_S) - 1)]
                        time.sleep(cd)
                    else:
                        consec_429 = 0
                        win10.append(0)
                    if ok:
                        summary_tasks[tid][arm].append(rec["verdict"])
                        done_arm = True
                        break
                if not done_arm:
                    summary_tasks[tid][arm].append("INVALID")

    q_end = probe_gpt1_quota("posthoc_symmetric_end")
    summary = {
        "posthoc_exploratory": True,
        "generated_utc": utc_now(),
        "note": "STRICTLY EXPLORATORY POST-HOC: does NOT replace or modify primary E1 (55/55) outcome.",
        "tasks": summary_tasks,
        "end_quota": q_end,
    }
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("POSTHOC_SYMMETRIC_SUMMARY:", json.dumps(summary), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
