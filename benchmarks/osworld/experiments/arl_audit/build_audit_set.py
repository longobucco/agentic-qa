#!/usr/bin/env python3
"""Pre-register disjoint calibration and verification audit sets for ARL offline audit.

Uses only metadata (result.json, eval.json, existence of conversation.jsonl) before
reading any trajectory or screenshot. Strictly excludes all 55 E1 confirmation tasks.
"""

from __future__ import annotations

import json
import pathlib
import random
from collections import Counter, defaultdict

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
OUT_DIR = REPO_ROOT / "benchmarks/osworld/experiments/arl_audit"
E1_PATH = REPO_ROOT / "docs/campaign_analysis/dossier_neon_20261124/campioni/insieme_conferma.json"

SOURCES = [
    ("pkgfix3pilot", "agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_official"),
    ("protocol361img3", "agent_computer_gpt6astra_max_codex01534_protocol361img3_official"),
]

SEED = 20261126


def pick_diverse(pool: list[dict], k: int, rng: random.Random) -> list[dict]:
    """Select k items maximizing application diversity deterministically."""
    by_app: dict[str, list[dict]] = defaultdict(list)
    for item in pool:
        by_app[item["app"]].append(item)
    apps = sorted(by_app.keys())
    for a in apps:
        rng.shuffle(by_app[a])
    rng.shuffle(apps)
    chosen = []
    while len(chosen) < k and any(by_app[a] for a in apps):
        for a in apps:
            if len(chosen) >= k:
                break
            if by_app[a]:
                chosen.append(by_app[a].pop())
    return chosen


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    e1_raw = json.loads(E1_PATH.read_text(encoding="utf-8"))
    e1_ids = {t["task_id"] if isinstance(t, dict) else t for t in e1_raw["task"]}
    assert len(e1_ids) == 55

    # Collect valid A0 episodes with conversation.jsonl (excluding E1)
    by_task: dict[str, dict[str, list[dict]]] = defaultdict(lambda: {"SUCCESS": [], "FAILURE": []})
    for exposure_label, sysname in SOURCES:
        root = REPO_ROOT / "benchmarks/osworld/results" / sysname
        if not root.exists():
            continue
        for rdir in sorted(root.glob("*/run_*")):
            tid = rdir.parent.name
            if tid in e1_ids:
                continue
            rp, ep, cp = rdir / "result.json", rdir / "eval.json", rdir / "conversation.jsonl"
            if not (rp.exists() and ep.exists() and cp.exists()):
                continue
            r = json.loads(rp.read_text(encoding="utf-8"))
            e = json.loads(ep.read_text(encoding="utf-8"))
            ev_cls = (r.get("infra_validity") or {}).get("evidence_class")
            verdict = e.get("verdict")
            if ev_cls != "AGENT_EVIDENCE" or verdict not in ("SUCCESS", "FAILURE"):
                continue
            steps = int(r.get("agent_steps_used") or 0)
            if steps < 3:
                continue
            app = (r.get("bucket") or "unknown").lower()
            by_task[tid][verdict].append({
                "task_id": tid,
                "app": app,
                "verdict": verdict,
                "steps_used": steps,
                "exposure_source": exposure_label,
                "system_name": sysname,
                "run_id": rdir.name,
                "rel_run_dir": str(rdir.relative_to(REPO_ROOT)),
            })

    rng = random.Random(SEED)

    # Tasks having both >=1 FAILURE and >=1 SUCCESS
    both_tasks = sorted(tid for tid, d in by_task.items() if d["FAILURE"] and d["SUCCESS"])
    fail_only_tasks = sorted(tid for tid, d in by_task.items() if d["FAILURE"] and not d["SUCCESS"])
    succ_only_tasks = sorted(tid for tid, d in by_task.items() if d["SUCCESS"] and not d["FAILURE"])

    rng.shuffle(both_tasks)
    # 6 BOTH tasks for calibration, 6 BOTH tasks for verification (disjoint)
    calib_both_tids = both_tasks[:6]
    verify_both_tids = both_tasks[6:12]
    used_tids = set(calib_both_tids) | set(verify_both_tids)

    fail_pool = [rng.choice(by_task[t]["FAILURE"]) for t in fail_only_tasks if t not in used_tids]
    succ_pool = [rng.choice(by_task[t]["SUCCESS"]) for t in succ_only_tasks if t not in used_tids]

    extra_fails = pick_diverse(fail_pool, 12, rng)
    extra_succs = pick_diverse(succ_pool, 12, rng)

    # Alternate into calibration and verification to keep app balance equal across both splits
    calib_fails_extra = extra_fails[0::2]
    verify_fails_extra = extra_fails[1::2]
    calib_succs_extra = extra_succs[0::2]
    verify_succs_extra = extra_succs[1::2]

    def build_split(both_tids, extra_f, extra_s, split_name):
        eps = []
        for tid in both_tids:
            f_ep = dict(rng.choice(by_task[tid]["FAILURE"]), split=split_name, pair_role="paired_both_fail")
            s_ep = dict(rng.choice(by_task[tid]["SUCCESS"]), split=split_name, pair_role="paired_both_succ")
            eps.extend([f_ep, s_ep])
        for ep in extra_f:
            eps.append(dict(ep, split=split_name, pair_role="unpaired_fail"))
        for ep in extra_s:
            eps.append(dict(ep, split=split_name, pair_role="unpaired_succ"))
        return eps

    calib_eps = build_split(calib_both_tids, calib_fails_extra, calib_succs_extra, "calibration")
    verify_eps = build_split(verify_both_tids, verify_fails_extra, verify_succs_extra, "verification")

    calib_tids = {e["task_id"] for e in calib_eps}
    verify_tids = {e["task_id"] for e in verify_eps}
    assert not (calib_tids & verify_tids), "Calibration and verification must be task-disjoint!"
    assert not ((calib_tids | verify_tids) & e1_ids), "Zero E1 overlap required!"

    out = {
        "audit_set_id": "arl_offline_audit_v1",
        "seed": SEED,
        "e1_excluded_count": len(e1_ids),
        "e1_overlap": 0,
        "calib_verify_task_overlap": 0,
        "summary": {
            "calibration_episodes": len(calib_eps),
            "calibration_fail": sum(e["verdict"] == "FAILURE" for e in calib_eps),
            "calibration_succ": sum(e["verdict"] == "SUCCESS" for e in calib_eps),
            "calibration_unique_tasks": len(calib_tids),
            "calibration_apps": dict(Counter(e["app"] for e in calib_eps)),
            "verification_episodes": len(verify_eps),
            "verification_fail": sum(e["verdict"] == "FAILURE" for e in verify_eps),
            "verification_succ": sum(e["verdict"] == "SUCCESS" for e in verify_eps),
            "verification_unique_tasks": len(verify_tids),
            "verification_apps": dict(Counter(e["app"] for e in verify_eps)),
        },
        "calibration": calib_eps,
        "verification": verify_eps,
    }
    (OUT_DIR / "audit_set_frozen.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out["summary"], indent=2))


if __name__ == "__main__":
    main()
