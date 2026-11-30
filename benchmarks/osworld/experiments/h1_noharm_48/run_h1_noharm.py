#!/usr/bin/env python3
"""Serial pair launcher for A0-clean-H1 no-harm (48 fresh tasks x 1 rep = 96 base runs).

Enforces:
- gpt1 weekly subscription quota ONLY; STOP if active_used_pct + reserve_pct > 77.0%.
- Handles weekly window reset (15:52 CET) explicitly in h1_noharm_quota_register.jsonl
  (logs `quota_window_reset` when reset_at changes and evaluates the new window reading).
- week_used=None NEVER treated as unlimited.
- Blinded stdout & blinded Pair-24 checkpoint.
- Post-run Daytona sandbox deletion verification after every episode.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.request

from collections import deque

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT))

from benchmarks.osworld.arms import A0_CLEAN_H1_CARD
from benchmarks.osworld.experiments.pilot_3arms.contamination_gate import classify_contamination
from benchmarks.osworld.experiments.pilot_3arms.focused_validity import classify_episode_validity

EXP_DIR = REPO_ROOT / "benchmarks/osworld/experiments/h1_noharm_48"
SCHEDULE_PATH = EXP_DIR / "h1_noharm_schedule_48.json"
MANIFEST_PATH = EXP_DIR / "h1_noharm_manifest.jsonl"
QUOTA_REGISTER = EXP_DIR / "h1_noharm_quota_register.jsonl"
CODEX_HOME = pathlib.Path.home() / ".codex-gpt/chain1/.codex"
AUTH_JSON = CODEX_HOME / "auth.json"

EXPECTED_IMAGE = (
    "ghcr.io/longobucco/osworld-ab@sha256:"
    "5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e"
)
EXPECTED_H1_SHA256 = hashlib.sha256(A0_CLEAN_H1_CARD.encode("utf-8")).hexdigest()
ARMS_PY_SHA256 = hashlib.sha256((REPO_ROOT / "benchmarks/osworld/arms.py").read_bytes()).hexdigest()

MAX_USED_PLUS_RESERVE_PCT = 77.0  # User rule: STOP if used_pct + block_reserve > 77%
BLOCK_6_PAIRS_RESERVE_PCT = 3.0
PAIR_RESERVE_PCT = 0.5
MAX_RELAUNCHES = 12  # Amendment 2: raised from 6 to 12 (infra-only)
COOLDOWN_429_STEPS_S = (60, 120, 300)  # Amendment 2: stepped cooldown after 429
TREE_SUFFIX = "pkgfix3c"
_LAST_RESET_AT: int | None = None
_RETRY_AFTER_RE = re.compile(r"retry-after\s*[:=]\s*([^\s,;]+)", re.IGNORECASE)

# Protocol Amendment 1 (2026-11-30T13:15:00Z, pre-outcome):
# A lexical hit in a `computer` `type` action is a non-blocking false positive iff it is
# prose typed into a document/field and contains NO paths, commands, host/repo URLs, or
# evaluator/gold references. Every other hit blocks execution as before.
_DISALLOWED_IN_TYPE_PROSE_RE = re.compile(
    r"(/Users/|/home/|benchmarks/osworld|osworld-ab|result\.json|eval\.json|"
    r"evaluation_examples|\bgit\s+|\bcat\s+|\bls\s+|\bgrep\s+|\bfind\s+|"
    r"\bpython3?\b|\bcurl\s+|\bwget\s+|localhost|127\.0\.0\.1|192\.168\.|"
    r"github\.com|\bevaluator\b|\bgold\b|ground_truth|\bchecker\b)",
    re.IGNORECASE,
)


def adjudicate_contamination_amended(contaminated: bool, evidence: list | None) -> dict:
    base = classify_contamination(contaminated, evidence)
    if not base["should_block"]:
        return {**base, "amendment_applied": False, "adjudication": "CLEAN_OR_BASE_EXEMPT"}
    if not evidence or not isinstance(evidence, list):
        return {**base, "amendment_applied": False, "adjudication": "BLOCKED_NO_EVIDENCE_LIST"}
    for item in evidence:
        if not isinstance(item, dict):
            return {**base, "amendment_applied": False, "adjudication": "BLOCKED_NON_DICT"}
        if item.get("tool") != "computer":
            return {**base, "amendment_applied": False, "adjudication": "BLOCKED_NON_COMPUTER_TOOL"}
        args = item.get("arguments") or {}
        if args.get("action") != "type":
            return {**base, "amendment_applied": False, "adjudication": "BLOCKED_NON_TYPE_ACTION"}
        txt = str(args.get("text") or "")
        if _DISALLOWED_IN_TYPE_PROSE_RE.search(txt):
            return {**base, "amendment_applied": False, "adjudication": "BLOCKED_DISALLOWED_TOKEN_IN_TYPE"}
    return {
        **base,
        "should_block": False,
        "amendment_applied": True,
        "adjudication": "FALSE_POSITIVE_PROSE_IN_TYPE_AMENDMENT_1",
    }


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def append_jsonl(path: pathlib.Path, obj: dict) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    print(json.dumps(obj, ensure_ascii=False), flush=True)


def probe_gpt1_quota(context: str) -> dict:
    global _LAST_RESET_AT
    tok = json.loads(AUTH_JSON.read_text(encoding="utf-8"))["tokens"]["access_token"]
    req = urllib.request.Request(
        "https://chatgpt.com/backend-api/wham/usage",
        headers={"Authorization": f"Bearer {tok}", "User-Agent": "codex-cli/0.153.4"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        d = json.loads(resp.read().decode("utf-8"))
    rl = d.get("rate_limit", {})
    pw = rl.get("primary_window") or {}
    sw = rl.get("secondary_window") or {}
    pw_used = pw.get("used_percent")
    sw_used = sw.get("used_percent")
    active_used = sw_used if sw_used is not None else pw_used
    reset_at = sw.get("reset_at") if sw_used is not None else pw.get("reset_at")
    reset_iso = (
        datetime.datetime.fromtimestamp(reset_at, tz=datetime.timezone.utc).isoformat()
        if reset_at
        else None
    )
    if _LAST_RESET_AT is not None and reset_at is not None and reset_at != _LAST_RESET_AT:
        append_jsonl(
            QUOTA_REGISTER,
            {
                "event": "quota_window_reset",
                "utc": utc_now(),
                "prev_reset_at": _LAST_RESET_AT,
                "new_reset_at": reset_at,
                "new_reset_at_utc": reset_iso,
                "new_active_used_pct": active_used,
            },
        )
    if reset_at is not None:
        _LAST_RESET_AT = reset_at

    rec = {
        "event": "quota_probe",
        "context": context,
        "utc": utc_now(),
        "account": "gpt1",
        "plan": d.get("plan_type"),
        "allowed": rl.get("allowed"),
        "limit_reached": rl.get("limit_reached"),
        "primary_used_pct": pw_used,
        "secondary_week_used_pct": sw_used,
        "active_used_pct": active_used,
        "residual_pct": (100.0 - float(active_used)) if active_used is not None else None,
        "reset_at": reset_at,
        "reset_at_utc": reset_iso,
    }
    append_jsonl(QUOTA_REGISTER, rec)
    return rec


def quota_allows(q: dict, reserve_pct: float) -> tuple[bool, str]:
    if not q.get("allowed") or q.get("limit_reached"):
        return False, "allowed=False or limit_reached=True"
    au = q.get("active_used_pct")
    if au is None:
        return False, "active_used_pct is None (never treated as unlimited)"
    if float(au) + reserve_pct > MAX_USED_PLUS_RESERVE_PCT:
        return False, f"active_used_pct ({au}%) + reserve ({reserve_pct}%) > {MAX_USED_PLUS_RESERVE_PCT}% cap"
    return True, "ok"


def extract_sandbox_id(controller_url: str | None) -> str | None:
    if not controller_url or "5000-" not in controller_url:
        return None
    return controller_url.split("5000-", 1)[1].split(".", 1)[0]


def verify_sandbox_deleted(sandbox_id: str | None) -> str:
    if not sandbox_id:
        return "NO_SANDBOX_ID"
    try:
        import warnings
        warnings.filterwarnings("ignore")
        from daytona_sdk import Daytona
        d = Daytona()
        sbs = d.list()
        for s in getattr(sbs, "items", sbs):
            if getattr(s, "id", None) == sandbox_id:
                try:
                    d.delete(s)
                    return "FORCE_DELETED"
                except Exception as exc:
                    return f"DELETE_FAILED:{exc}"
        return "ABSENT_DELETED"
    except Exception as exc:
        return f"CHECK_ERROR:{exc}"


def run_single_episode(pair_index: int, task_id: str, arm_label: str, run_slot: int, is_relaunch: bool) -> tuple[bool, dict]:
    is_h1 = arm_label == "A0-clean-H1"
    arm_env = "a0_clean_h1" if is_h1 else ""
    sys_name = (
        f"agent_computer_gpt6astra_max_codex01534_{TREE_SUFFIX}_a0cleanh1_official"
        if is_h1
        else f"agent_computer_gpt6astra_max_codex01534_{TREE_SUFFIX}_official"
    )
    env = os.environ.copy()
    env["CODEX_HOME"] = str(CODEX_HOME)
    env["OSW_ASTRA_SYSTEM_SUFFIX"] = TREE_SUFFIX
    env["OSW_ASTRA_ARM"] = arm_env

    cmd = [str(REPO_ROOT / ".venv/bin/python"), "-m", "benchmarks.osworld.run", "--system", sys_name, "--ids", task_id, "--runs", str(run_slot)]
    t0 = time.monotonic()
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), env=env, capture_output=True, text=True)
    wall_s = round(time.monotonic() - t0, 1)

    run_dir = REPO_ROOT / "benchmarks/osworld/results" / sys_name / task_id / f"run_{run_slot}"
    res_path = run_dir / "result.json"
    eval_path = run_dir / "eval.json"

    if proc.returncode != 0 or not res_path.exists():
        rec = {"event": "episode_error", "utc": utc_now(), "pair_index": pair_index, "task_id": task_id, "arm": arm_label, "rc": proc.returncode, "wall_s": wall_s, "stderr_tail": proc.stderr[-400:]}
        append_jsonl(MANIFEST_PATH, rec)
        return False, rec

    r = json.loads(res_path.read_text(encoding="utf-8"))
    e = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.exists() else {}
    prov = r.get("provenance") or {}
    ev_cls = (r.get("infra_validity") or {}).get("evidence_class")
    verdict = e.get("verdict")
    is_valid, val_reason = classify_episode_validity(ev_cls, verdict, e.get("reason"), r.get("agent_returncode"))
    contam_adj = adjudicate_contamination_amended(bool(r.get("contaminated")), r.get("contamination_evidence"))

    arm_hash_actual = prov.get("arm_addendum_sha256")
    arm_hash_ok = (arm_hash_actual == EXPECTED_H1_SHA256) if is_h1 else (not arm_hash_actual)
    image_ok = prov.get("image") == EXPECTED_IMAGE
    sb_id = extract_sandbox_id(prov.get("controller_url"))
    sb_cleanup = verify_sandbox_deleted(sb_id)
    api_err = r.get("agent_api_error_status")
    is_429 = (str(api_err) == "429") or ("429" in str(val_reason))
    retry_after = None
    stderr_p = run_dir / "codex_stderr.txt"
    if is_429 and stderr_p.exists():
        m_ra = _RETRY_AFTER_RE.search(stderr_p.read_text(encoding="utf-8", errors="ignore"))
        if m_ra:
            retry_after = m_ra.group(1)
    is_tsv = (val_reason == "tool_surface_violation_official_failure") or (int(r.get("agent_non_computer_tool_calls") or 0) > 0)

    rec = {
        "event": "episode_done",
        "utc": utc_now(),
        "pair_index": pair_index,
        "run_slot": run_slot,
        "is_relaunch": is_relaunch,
        "task_id": task_id,
        "arm": arm_label,
        "system_name": sys_name,
        "run_dir": str(run_dir.relative_to(REPO_ROOT)),
        "sandbox_id": sb_id,
        "sandbox_cleanup": sb_cleanup,
        "wall_s": wall_s,
        "steps_used": r.get("agent_steps_used"),
        "answer": r.get("answer"),
        "verdict": verdict,
        "reward": e.get("reward"),
        "evidence_class": ev_cls,
        "is_valid": is_valid,
        "validity_reason": val_reason,
        "is_tool_surface_violation": is_tsv,
        "api_error_status": api_err,
        "is_429": is_429,
        "retry_after_header": retry_after,
        "contaminated": r.get("contaminated"),
        "contamination_should_block": contam_adj["should_block"],
        "contamination_adjudication": contam_adj["adjudication"],
        "contamination_amendment_applied": contam_adj["amendment_applied"],
        "arms_py_sha256": ARMS_PY_SHA256,
        "arm_addendum_sha256": arm_hash_actual,
        "arm_hash_ok": arm_hash_ok,
        "image": prov.get("image"),
        "image_ok": image_ok,
        "harness_commit": prov.get("harness_commit"),
        "harness_dirty": prov.get("harness_dirty"),
        "api_cost_usd_ref": r.get("agent_estimated_api_cost_usd"),
    }
    with MANIFEST_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    blinded = {
        "event": "episode_done_blinded",
        "utc": rec["utc"],
        "pair_index": pair_index,
        "run_slot": run_slot,
        "is_relaunch": is_relaunch,
        "task_id": task_id[:8],
        "arm": arm_label,
        "wall_s": wall_s,
        "is_valid": is_valid,
        "is_429": is_429,
        "arm_hash_ok": arm_hash_ok,
        "image_ok": image_ok,
        "harness_dirty": rec["harness_dirty"],
        "sandbox_cleanup": sb_cleanup,
    }
    print(json.dumps(blinded, ensure_ascii=False), flush=True)
    infra_ok = arm_hash_ok and image_ok and (not contam_adj["should_block"]) and (rec["harness_dirty"] is not True)
    return infra_ok, rec


def run_noharm(start_pair: int, end_pair: int) -> int:
    sched = json.loads(SCHEDULE_PATH.read_text(encoding="utf-8"))
    pairs = sched["pairs"]
    assert len(pairs) == 48

    done_pairs: set[int] = set()
    done_arms: dict[tuple[int, str], dict] = {}
    failed_slot1: set[tuple[int, str]] = set()
    relaunches = 0
    total_429 = 0
    consec_429 = 0
    recent_429_win: deque[int] = deque(maxlen=10)
    cum_delta_fd = 0
    if MANIFEST_PATH.exists():
        for line in MANIFEST_PATH.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            o = json.loads(line)
            if o.get("event") == "pair_done":
                done_pairs.add(int(o["pair_index"]))
                cum_delta_fd = int(o.get("cum_delta_fd", cum_delta_fd))
            elif o.get("event") == "episode_done":
                key = (int(o["pair_index"]), o["arm"])
                if o.get("is_valid"):
                    done_arms[key] = o
                elif int(o.get("run_slot", 1)) == 1:
                    failed_slot1.add(key)
                if o.get("is_relaunch"):
                    relaunches += 1
                if o.get("is_429"):
                    total_429 += 1
                    recent_429_win.append(1)
                else:
                    recent_429_win.append(0)

    append_jsonl(
        MANIFEST_PATH,
        {
            "event": "noharm_segment_start",
            "utc": utc_now(),
            "start_pair": start_pair,
            "end_pair": end_pair,
            "already_done_pairs": len(done_pairs),
            "arms_py_sha256": ARMS_PY_SHA256,
            "expected_h1_sha256": EXPECTED_H1_SHA256,
            "expected_image": EXPECTED_IMAGE,
            "suffix": TREE_SUFFIX,
        },
    )

    last_block_probed: int | None = None
    prev_invalid_reason: str | None = None

    for pair in pairs:
        pidx = int(pair["pair_index"])
        if pidx < start_pair or pidx > end_pair or pidx in done_pairs:
            continue

        blk = int(pair["block_id"])
        if last_block_probed != blk:
            q = probe_gpt1_quota(f"noharm_block{blk}_pre_pair{pidx}")
            last_block_probed = blk
            ok_q, reason = quota_allows(q, BLOCK_6_PAIRS_RESERVE_PCT)
            if not ok_q:
                append_jsonl(MANIFEST_PATH, {"event": "STOP_QUOTA_GATE", "utc": utc_now(), "pair_index": pidx, "block_id": blk, "reason": reason})
                return 2
        else:
            q = probe_gpt1_quota(f"noharm_pair{pidx}_pre")
            ok_q, reason = quota_allows(q, PAIR_RESERVE_PCT)
            if not ok_q:
                append_jsonl(MANIFEST_PATH, {"event": "STOP_QUOTA_GATE", "utc": utc_now(), "pair_index": pidx, "block_id": blk, "reason": reason})
                return 2

        pair_recs: dict[str, dict] = {}
        pair_valid = True

        for arm_label in pair["arm_order"]:
            if (pidx, arm_label) in done_arms:
                pair_recs[arm_label] = done_arms[(pidx, arm_label)]
                continue
            arm_ok = False
            att_list = (2,) if (pidx, arm_label) in failed_slot1 else (1, 2)
            for att in att_list:
                is_rel = att == 2
                if is_rel and relaunches >= MAX_RELAUNCHES:
                    break
                if is_rel:
                    relaunches += 1
                infra_ok, rec = run_single_episode(pidx, pair["task_id"], arm_label, att, is_rel)
                pair_recs[arm_label] = rec

                if rec.get("is_429"):
                    total_429 += 1
                    consec_429 += 1
                    recent_429_win.append(1)
                    win_429 = sum(recent_429_win)
                    if consec_429 >= 2 or win_429 >= 3:
                        append_jsonl(MANIFEST_PATH, {"event": "STOP_429_BURST", "utc": utc_now(), "pair_index": pidx, "total_429": total_429, "consec_429": consec_429, "win10_429": win_429, "retry_after": rec.get("retry_after_header")})
                        return 9
                    cd_s = COOLDOWN_429_STEPS_S[min(total_429 - 1, len(COOLDOWN_429_STEPS_S) - 1)]
                    append_jsonl(MANIFEST_PATH, {"event": "cooldown_429", "utc": utc_now(), "pair_index": pidx, "cooldown_s": cd_s, "retry_after": rec.get("retry_after_header")})
                    time.sleep(cd_s)
                else:
                    consec_429 = 0
                    recent_429_win.append(0)

                if not infra_ok:
                    append_jsonl(MANIFEST_PATH, {"event": "STOP_INFRA_DEFECT", "utc": utc_now(), "pair_index": pidx, "arm": arm_label})
                    return 4

                if rec.get("is_valid"):
                    prev_invalid_reason = None
                    arm_ok = True
                    break
                else:
                    vr = rec.get("validity_reason")
                    if prev_invalid_reason == vr:
                        append_jsonl(MANIFEST_PATH, {"event": "STOP_CONSECUTIVE_INVALIDS", "utc": utc_now(), "pair_index": pidx, "reason": vr})
                        return 7
                    prev_invalid_reason = vr
            if not arm_ok:
                pair_valid = False

        pair_delta_fd = 0
        if int(pair["infeasible_flag"]) == 1 and pair_valid:
            r_a0 = pair_recs.get("A0-pkgfix3", {})
            r_h1 = pair_recs.get("A0-clean-H1", {})
            fd_a0 = 1 if (r_a0.get("verdict") == "FAILURE" and str(r_a0.get("answer", "")).upper() == "DONE") else 0
            fd_h1 = 1 if (r_h1.get("verdict") == "FAILURE" and str(r_h1.get("answer", "")).upper() == "DONE") else 0
            pair_delta_fd = fd_h1 - fd_a0
            cum_delta_fd += pair_delta_fd

        done_pairs.add(pidx)
        append_jsonl(
            MANIFEST_PATH,
            {
                "event": "pair_done",
                "utc": utc_now(),
                "pair_index": pidx,
                "block_id": blk,
                "task_id": pair["task_id"],
                "pair_valid": pair_valid,
                "infeasible_flag": int(pair["infeasible_flag"]),
                "pair_delta_fd": pair_delta_fd,
                "cum_delta_fd": cum_delta_fd,
                "relaunches_used": relaunches,
                "total_429": total_429,
            },
        )

        if cum_delta_fd >= 2:
            append_jsonl(MANIFEST_PATH, {"event": "STOP_FALSE_DONE_RULE", "utc": utc_now(), "pair_index": pidx, "cum_delta_fd": cum_delta_fd})
            return 8
        if pair_delta_fd > 0 and cum_delta_fd == 1:
            append_jsonl(MANIFEST_PATH, {"event": "PAUSE_FALSE_DONE_AUDIT", "utc": utc_now(), "pair_index": pidx, "cum_delta_fd": cum_delta_fd})
            return 8

        if pidx == 24:
            q_cp = probe_gpt1_quota("noharm_checkpoint_pair24")
            append_jsonl(
                MANIFEST_PATH,
                {
                    "event": "CHECKPOINT_PAIR_24_BLINDED",
                    "utc": utc_now(),
                    "pairs_completed": len(done_pairs),
                    "relaunches_used": relaunches,
                    "total_429": total_429,
                    "cum_delta_fd": cum_delta_fd,
                    "quota_used_pct": q_cp.get("active_used_pct"),
                    "quota_residual_pct": q_cp.get("residual_pct"),
                },
            )

    q_end = probe_gpt1_quota(f"noharm_segment_end_{start_pair}_{end_pair}")
    append_jsonl(
        MANIFEST_PATH,
        {
            "event": "noharm_segment_complete",
            "utc": utc_now(),
            "start_pair": start_pair,
            "end_pair": end_pair,
            "pairs_completed": len(done_pairs),
            "relaunches_used": relaunches,
            "total_429": total_429,
            "cum_delta_fd": cum_delta_fd,
            "end_quota_used_pct": q_end.get("active_used_pct"),
        },
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe-only", action="store_true")
    ap.add_argument("--start-pair", type=int, default=1)
    ap.add_argument("--end-pair", type=int, default=48)
    args = ap.parse_args()
    if args.probe_only:
        q = probe_gpt1_quota("pre_launch_gate_probe")
        ok, reason = quota_allows(q, BLOCK_6_PAIRS_RESERVE_PCT)
        print(f"QUOTA_GATE_PASS: {ok} ({reason})")
        return 0 if ok else 2
    return run_noharm(args.start_pair, args.end_pair)


if __name__ == "__main__":
    sys.exit(main())
