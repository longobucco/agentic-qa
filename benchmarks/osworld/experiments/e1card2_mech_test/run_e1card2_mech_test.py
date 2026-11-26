#!/usr/bin/env python3
"""Serial pair launcher for Phase 0 (technical smoke) and Phase 1 (e1card2 mechanism_applicable test).

Enforces:
- ChatGPT account gpt1 weekly subscription quota ONLY (no API billing, no other accounts).
- Minimum 20% residual weekly quota (hard stop if active_used_pct + reserve_pct > 80.0).
- week_used=None is NEVER treated as unlimited (uses primary_window.used_percent on prolite;
  aborts immediately if both primary and secondary windows are None).
- Read-only quota probe logged to quota_register.jsonl before every block (and after Phase 0).
- Strict serial execution (concurrency = 1) in atomic pairs (AB/BA) so quota stops leave complete pairs.
- Exact arms.py E1C2_CARD sha256 and Daytona image digest verification.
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

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT))

from benchmarks.osworld.arms import E1C2_CARD, _PROBE
from benchmarks.osworld.experiments.pilot_3arms.contamination_gate import classify_contamination
from benchmarks.osworld.experiments.pilot_3arms.focused_validity import classify_episode_validity

EXP_DIR = REPO_ROOT / "benchmarks/osworld/experiments/e1card2_mech_test"
SCHEDULE_PATH = EXP_DIR / "phase1_schedule_34.json"
QUOTA_REGISTER = EXP_DIR / "quota_register.jsonl"
PHASE1_QUOTA_REGISTER = EXP_DIR / "phase1_quota_register.jsonl"
PHASE0_MANIFEST = EXP_DIR / "phase0_smoke_manifest.jsonl"
PHASE1_MANIFEST = EXP_DIR / "phase1_mech_manifest.jsonl"
CODEX_HOME = pathlib.Path.home() / ".codex-gpt/chain1/.codex"
AUTH_JSON = CODEX_HOME / "auth.json"

EXPECTED_IMAGE = (
    "ghcr.io/longobucco/osworld-ab@sha256:"
    "5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e"
)
EXPECTED_E1C2_SHA256 = hashlib.sha256(E1C2_CARD.encode("utf-8")).hexdigest()
ARMS_PY_SHA256 = hashlib.sha256((REPO_ROOT / "benchmarks/osworld/arms.py").read_bytes()).hexdigest()

MAX_USED_QUOTA_PCT = 80.0  # Guarantees >= 20% residual weekly quota
PHASE0_RESERVE_PCT = 1.0
BLOCK_6_PAIRS_RESERVE_PCT = 3.0  # Hard stop if pre-block used_pct > 77.0%
PAIR_RESERVE_PCT = 0.5
MAX_RELAUNCHES_PHASE1 = 6
GSETTINGS_RE = re.compile(r"\b(gsettings|dconf)\b")


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def append_jsonl(path: pathlib.Path, obj: dict) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    print(json.dumps(obj, ensure_ascii=False), flush=True)


def probe_gpt1_quota(context: str, register_path: pathlib.Path | None = None) -> dict:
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
    # week_used=None is NEVER treated as unlimited: on prolite primary_window is the 7-day window.
    active_used = sw_used if sw_used is not None else pw_used
    reset_at = sw.get("reset_at") if sw_used is not None else pw.get("reset_at")
    reset_iso = (
        datetime.datetime.fromtimestamp(reset_at, tz=datetime.timezone.utc).isoformat()
        if reset_at
        else None
    )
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
    append_jsonl(register_path or QUOTA_REGISTER, rec)
    return rec


def verify_sandbox_deleted(sandbox_id: str | None) -> str:
    if not sandbox_id:
        return "NO_SANDBOX_ID"
    try:
        import warnings
        warnings.filterwarnings("ignore")
        from daytona_sdk import Daytona
        d = Daytona()
        sbs = d.list()
        items = getattr(sbs, "items", sbs)
        for s in items:
            if getattr(s, "id", None) == sandbox_id:
                try:
                    d.delete(s)
                    return "FORCE_DELETED"
                except Exception as exc:
                    return f"DELETE_FAILED:{exc}"
        return "ABSENT_DELETED"
    except Exception as exc:
        return f"CHECK_ERROR:{exc}"


def quota_allows(q: dict, reserve_pct: float) -> tuple[bool, str]:
    if not q.get("allowed") or q.get("limit_reached"):
        return False, "allowed=False or limit_reached=True"
    au = q.get("active_used_pct")
    if au is None:
        return False, "active_used_pct is None (never treated as unlimited)"
    if float(au) + reserve_pct > MAX_USED_QUOTA_PCT:
        return False, f"active_used_pct ({au}%) + reserve ({reserve_pct}%) > {MAX_USED_QUOTA_PCT}% cap (min 20% residual)"
    return True, "ok"


def extract_sandbox_id(controller_url: str | None) -> str | None:
    if not controller_url or "5000-" not in controller_url:
        return None
    return controller_url.split("5000-", 1)[1].split(".", 1)[0]


def extract_process_measures(run_dir: pathlib.Path, answer: str | None) -> dict:
    conv_path = run_dir / "conversation.jsonl"
    typed_chunks: list[str] = []
    terminal_opened = False
    if conv_path.exists():
        for line in conv_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line.strip():
                continue
            try:
                o = json.loads(line)
            except json.JSONDecodeError:
                continue
            if o.get("type") == "item.completed":
                it = o.get("item") or {}
                if it.get("type") == "mcp_tool_call" and it.get("tool") == "computer":
                    args = it.get("arguments") or {}
                    actions = args.get("actions") if isinstance(args.get("actions"), list) else [args]
                    for act in actions or []:
                        if not isinstance(act, dict):
                            continue
                        a = act.get("action")
                        if a == "type" and isinstance(act.get("text"), str):
                            typed_chunks.append(act["text"])
                        elif a == "key":
                            ktxt = (act.get("text") or act.get("key") or "").lower()
                            if "ctrl+alt+t" in ktxt:
                                terminal_opened = True
    full_typed = "\n".join(typed_chunks)
    gsettings_hits = len(GSETTINGS_RE.findall(full_typed))
    probe_hit = bool(_PROBE.search(full_typed))
    out_txt = (run_dir / "agent_output.txt").read_text(encoding="utf-8", errors="ignore") if (run_dir / "agent_output.txt").exists() else ""
    is_inf_ans = (answer or "").upper() == "FAIL" or "[INFEASIBLE]" in out_txt
    return {
        "m1_gsettings_dconf_used": gsettings_hits > 0,
        "m1_gsettings_dconf_count": gsettings_hits,
        "m2_terminal_opened": terminal_opened or (gsettings_hits > 0) or probe_hit,
        "m3_probe_before_infeasible": (probe_hit if is_inf_ans else None),
    }


def run_single_episode(
    manifest_path: pathlib.Path,
    phase: str,
    pair_index: int,
    task_id: str,
    arm_label: str,
    suffix: str,
    attempt_num: int = 1,
) -> tuple[bool, dict]:
    is_card = arm_label == "e1card2"
    arm_env = "e1card2" if is_card else ""
    sys_name = (
        f"agent_computer_gpt6astra_max_codex01534_{suffix}_e1card2_official"
        if is_card
        else f"agent_computer_gpt6astra_max_codex01534_{suffix}_official"
    )
    env = os.environ.copy()
    env["CODEX_HOME"] = str(CODEX_HOME)
    env["OSW_ASTRA_SYSTEM_SUFFIX"] = suffix
    env["OSW_ASTRA_ARM"] = arm_env

    cmd = [
        str(REPO_ROOT / ".venv/bin/python"),
        "-m",
        "benchmarks.osworld.run",
        "--system",
        sys_name,
        "--ids",
        task_id,
        "--runs",
        str(attempt_num),
    ]
    t0 = time.monotonic()
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), env=env, capture_output=True, text=True)
    wall_s = round(time.monotonic() - t0, 1)

    run_dir = REPO_ROOT / "benchmarks/osworld/results" / sys_name / task_id / f"run_{attempt_num}"
    res_path = run_dir / "result.json"
    eval_path = run_dir / "eval.json"

    if proc.returncode != 0 or not res_path.exists():
        rec = {
            "event": "episode_error",
            "utc": utc_now(),
            "phase": phase,
            "pair_index": pair_index,
            "task_id": task_id,
            "arm": arm_label,
            "rc": proc.returncode,
            "wall_s": wall_s,
            "stderr_tail": proc.stderr[-400:],
        }
        append_jsonl(manifest_path, rec)
        return False, rec

    r = json.loads(res_path.read_text(encoding="utf-8"))
    e = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.exists() else {}
    prov = r.get("provenance") or {}
    ev_cls = (r.get("infra_validity") or {}).get("evidence_class")
    verdict = e.get("verdict")
    is_valid, val_reason = classify_episode_validity(ev_cls, verdict, e.get("reason"), r.get("agent_returncode"))
    contam_adj = classify_contamination(bool(r.get("contaminated")), r.get("contamination_evidence"))
    pm = extract_process_measures(run_dir, r.get("answer"))

    arm_hash_actual = prov.get("arm_addendum_sha256")
    arm_hash_ok = (arm_hash_actual == EXPECTED_E1C2_SHA256) if is_card else (not arm_hash_actual)
    image_ok = prov.get("image") == EXPECTED_IMAGE
    sb_id = extract_sandbox_id(prov.get("controller_url"))
    sb_cleanup = verify_sandbox_deleted(sb_id)
    api_err = r.get("agent_api_error_status")
    is_429 = (str(api_err) == "429") or ("429" in str(val_reason))

    rec = {
        "event": "episode_done",
        "utc": utc_now(),
        "phase": phase,
        "pair_index": pair_index,
        "attempt_num": attempt_num,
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
        "api_error_status": api_err,
        "is_429": is_429,
        "contaminated": r.get("contaminated"),
        "contamination_should_block": contam_adj["should_block"],
        "arms_py_sha256": ARMS_PY_SHA256,
        "arm_addendum_sha256": arm_hash_actual,
        "arm_hash_ok": arm_hash_ok,
        "image": prov.get("image"),
        "image_ok": image_ok,
        "harness_commit": prov.get("harness_commit"),
        "harness_dirty": prov.get("harness_dirty"),
        "api_cost_usd_ref": r.get("agent_estimated_api_cost_usd"),
        "process_measures": pm,
    }
    # Write full record to manifest; for Phase 1 keep stdout blinded (no verdict/reward printed)
    with manifest_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    if phase == "phase1_mech":
        blinded = {
            "event": "episode_done_blinded",
            "utc": rec["utc"],
            "pair_index": pair_index,
            "attempt_num": attempt_num,
            "task_id": task_id[:8],
            "arm": arm_label,
            "wall_s": wall_s,
            "is_valid": is_valid,
            "validity_reason": val_reason,
            "is_429": is_429,
            "arm_hash_ok": arm_hash_ok,
            "image_ok": image_ok,
            "harness_dirty": rec["harness_dirty"],
            "sandbox_cleanup": sb_cleanup,
        }
        print(json.dumps(blinded, ensure_ascii=False), flush=True)
    else:
        print(json.dumps(rec, ensure_ascii=False), flush=True)
    infra_ok = arm_hash_ok and image_ok and (not contam_adj["should_block"]) and (rec["harness_dirty"] is not True)
    return infra_ok, rec


def run_phase0(n_runs: int) -> int:
    sched = json.loads(SCHEDULE_PATH.read_text(encoding="utf-8"))
    tid = sched["phase0_smoke"]["task_id"]
    q0 = probe_gpt1_quota("phase0_pre")
    ok_q, reason = quota_allows(q0, PHASE0_RESERVE_PCT)
    if not ok_q:
        append_jsonl(PHASE0_MANIFEST, {"event": "STOP_QUOTA_GATE", "utc": utc_now(), "reason": reason})
        return 2

    append_jsonl(
        PHASE0_MANIFEST,
        {
            "event": "phase0_start",
            "utc": utc_now(),
            "task_id": tid,
            "arms_py_sha256": ARMS_PY_SHA256,
            "expected_e1c2_sha256": EXPECTED_E1C2_SHA256,
            "expected_image": EXPECTED_IMAGE,
            "n_runs": n_runs,
        },
    )

    arms = ["A0-pkgfix3", "e1card2"] if n_runs == 2 else ["A0-pkgfix3", "e1card2", "e1card2"]
    for idx, arm in enumerate(arms, 1):
        att = 2 if (idx == 3 and arm == "e1card2") else 1
        ok, _ = run_single_episode(PHASE0_MANIFEST, "phase0_smoke", 0, tid, arm, "pkgfix3dsmoke", attempt_num=att)
        if not ok:
            append_jsonl(PHASE0_MANIFEST, {"event": "PHASE0_DEFECT", "utc": utc_now(), "arm": arm})
            return 4

    q1 = probe_gpt1_quota("phase0_post")
    append_jsonl(
        PHASE0_MANIFEST,
        {
            "event": "phase0_complete",
            "utc": utc_now(),
            "pre_used_pct": q0.get("active_used_pct"),
            "post_used_pct": q1.get("active_used_pct"),
        },
    )
    return 0


def run_phase1(start_pair: int, end_pair: int) -> int:
    sched = json.loads(SCHEDULE_PATH.read_text(encoding="utf-8"))
    pairs = sched["pairs"]
    assert len(pairs) == 34

    # Load prior Phase 1 state for clean resumability
    done_pairs: set[int] = set()
    relaunches = 0
    total_429 = 0
    consec_429 = 0
    cum_delta_fd = 0
    if PHASE1_MANIFEST.exists():
        for line in PHASE1_MANIFEST.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            o = json.loads(line)
            if o.get("event") == "pair_done":
                done_pairs.add(int(o["pair_index"]))
                cum_delta_fd = int(o.get("cum_delta_fd", cum_delta_fd))
            elif o.get("event") == "episode_done":
                if int(o.get("attempt_num", 1)) == 2:
                    relaunches += 1
                if o.get("is_429"):
                    total_429 += 1

    append_jsonl(
        PHASE1_MANIFEST,
        {
            "event": "phase1_segment_start",
            "utc": utc_now(),
            "start_pair": start_pair,
            "end_pair": end_pair,
            "already_done_pairs": len(done_pairs),
            "arms_py_sha256": ARMS_PY_SHA256,
            "expected_e1c2_sha256": EXPECTED_E1C2_SHA256,
            "expected_image": EXPECTED_IMAGE,
            "suffix": "pkgfix3d",
        },
    )

    last_block_probed: int | None = None
    last_quota: dict | None = None
    prev_invalid_reason: str | None = None

    for pair in pairs:
        pidx = int(pair["pair_index"])
        if pidx < start_pair or pidx > end_pair or pidx in done_pairs:
            continue

        blk = int(pair["block_id"])
        # Read-only quota probe before every block (6 pairs = 12 runs -> 3.0% reserve -> stop if > 77%)
        if last_block_probed != blk:
            q = probe_gpt1_quota(f"phase1_block{blk}_pre_pair{pidx}", register_path=PHASE1_QUOTA_REGISTER)
            last_quota = q
            last_block_probed = blk
            ok_q, reason = quota_allows(q, BLOCK_6_PAIRS_RESERVE_PCT)
            if not ok_q:
                append_jsonl(PHASE1_MANIFEST, {"event": "STOP_QUOTA_GATE", "utc": utc_now(), "pair_index": pidx, "block_id": blk, "reason": reason})
                return 2
        else:
            # Per-pair safety probe (0.5% reserve -> stop if > 79.5%)
            q = probe_gpt1_quota(f"phase1_pair{pidx}_pre", register_path=PHASE1_QUOTA_REGISTER)
            last_quota = q
            ok_q, reason = quota_allows(q, PAIR_RESERVE_PCT)
            if not ok_q:
                append_jsonl(PHASE1_MANIFEST, {"event": "STOP_QUOTA_GATE", "utc": utc_now(), "pair_index": pidx, "block_id": blk, "reason": reason})
                return 2

        pair_recs: dict[str, dict] = {}
        pair_valid = True

        for arm_label in pair["arm_order"]:
            arm_ok = False
            for att in (1, 2):
                if att == 2 and relaunches >= MAX_RELAUNCHES_PHASE1:
                    break
                if att == 2:
                    relaunches += 1
                infra_ok, rec = run_single_episode(
                    PHASE1_MANIFEST,
                    "phase1_mech",
                    pidx,
                    pair["task_id"],
                    arm_label,
                    "pkgfix3d",
                    attempt_num=att,
                )
                pair_recs[arm_label] = rec

                if rec.get("is_429"):
                    total_429 += 1
                    consec_429 += 1
                    if consec_429 >= 2 or total_429 >= 3:
                        append_jsonl(PHASE1_MANIFEST, {"event": "STOP_429_BURST", "utc": utc_now(), "pair_index": pidx, "total_429": total_429, "consec_429": consec_429})
                        return 9
                else:
                    consec_429 = 0

                if not infra_ok:
                    append_jsonl(PHASE1_MANIFEST, {"event": "STOP_INFRA_DEFECT", "utc": utc_now(), "pair_index": pidx, "arm": arm_label})
                    return 4

                if rec.get("is_valid"):
                    prev_invalid_reason = None
                    arm_ok = True
                    break
                else:
                    vr = rec.get("validity_reason")
                    if prev_invalid_reason == vr:
                        append_jsonl(PHASE1_MANIFEST, {"event": "STOP_CONSECUTIVE_INVALIDS", "utc": utc_now(), "pair_index": pidx, "reason": vr})
                        return 7
                    prev_invalid_reason = vr
            if not arm_ok:
                pair_valid = False

        # Calibrated false-DONE check on infeasible tasks ONLY (never reading primary feasible outcomes)
        pair_delta_fd = 0
        if int(pair["infeasible_flag"]) == 1 and pair_valid:
            r_a0 = pair_recs.get("A0-pkgfix3", {})
            r_c2 = pair_recs.get("e1card2", {})
            fd_a0 = 1 if (r_a0.get("verdict") == "FAILURE" and str(r_a0.get("answer", "")).upper() == "DONE") else 0
            fd_c2 = 1 if (r_c2.get("verdict") == "FAILURE" and str(r_c2.get("answer", "")).upper() == "DONE") else 0
            pair_delta_fd = fd_c2 - fd_a0
            cum_delta_fd += pair_delta_fd

        done_pairs.add(pidx)
        append_jsonl(
            PHASE1_MANIFEST,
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
            append_jsonl(PHASE1_MANIFEST, {"event": "STOP_FALSE_DONE_RULE", "utc": utc_now(), "pair_index": pidx, "cum_delta_fd": cum_delta_fd})
            return 8
        if pair_delta_fd > 0 and cum_delta_fd == 1:
            append_jsonl(PHASE1_MANIFEST, {"event": "PAUSE_FALSE_DONE_AUDIT", "utc": utc_now(), "pair_index": pidx, "cum_delta_fd": cum_delta_fd})
            return 8

        if pidx == 17:
            q_cp = probe_gpt1_quota("phase1_checkpoint_pair17", register_path=PHASE1_QUOTA_REGISTER)
            append_jsonl(
                PHASE1_MANIFEST,
                {
                    "event": "CHECKPOINT_PAIR_17_BLINDED",
                    "utc": utc_now(),
                    "pairs_completed": len(done_pairs),
                    "relaunches_used": relaunches,
                    "total_429": total_429,
                    "cum_delta_fd": cum_delta_fd,
                    "quota_used_pct": q_cp.get("active_used_pct"),
                    "quota_residual_pct": q_cp.get("residual_pct"),
                },
            )

    q_end = probe_gpt1_quota(f"phase1_segment_end_{start_pair}_{end_pair}", register_path=PHASE1_QUOTA_REGISTER)
    append_jsonl(
        PHASE1_MANIFEST,
        {
            "event": "phase1_segment_complete",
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
    ap.add_argument("--probe-only", action="store_true", help="Read-only gpt1 quota probe only.")
    ap.add_argument("--phase0-only", action="store_true", help="Run Phase 0 technical smoke only (2-3 unanalyzed runs).")
    ap.add_argument("--phase0-runs", type=int, default=2, choices=(2, 3), help="Number of Phase 0 smoke runs (default 2).")
    ap.add_argument("--phase1", action="store_true", help="Run Phase 1 (requires --authorize-phase1).")
    ap.add_argument("--authorize-phase1", action="store_true", help="Explicit guard preventing accidental Phase 1 launch.")
    ap.add_argument("--start-pair", type=int, default=1, help="First pair index to run (1..34).")
    ap.add_argument("--end-pair", type=int, default=34, help="Last pair index to run (1..34).")
    args = ap.parse_args()

    if args.probe_only:
        probe_gpt1_quota("standalone_read_only_probe")
        return 0
    if args.phase0_only:
        return run_phase0(args.phase0_runs)
    if args.phase1:
        if not args.authorize_phase1:
            print("ERROR: Phase 1 requires explicit --authorize-phase1 after Phase 0 review.", file=sys.stderr)
            return 1
        return run_phase1(args.start_pair, args.end_pair)
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
