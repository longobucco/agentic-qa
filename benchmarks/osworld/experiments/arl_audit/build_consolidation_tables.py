#!/usr/bin/env python3
"""Build the 361-task exposure registry and consolidated failure model from frozen metadata.

Reads only metadata, manifests, phase3_sets.json, and dossier aggregate CSVs.
Never reads raw trajectories of the 55 E1 confirmation tasks.
"""

from __future__ import annotations

import csv
import json
import pathlib
from collections import Counter, defaultdict

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
OUT_DIR = REPO_ROOT / "docs/consolidation_20261126"
DOSSIER_DIR = REPO_ROOT / "docs/campaign_analysis/dossier_neon_20261124"
PILOT_DIR = REPO_ROOT / "benchmarks/osworld/experiments/pilot_3arms"
ARL_DIR = REPO_ROOT / "benchmarks/osworld/experiments/arl_audit"


def load_manifest_tids(path: pathlib.Path) -> set[str]:
    tids = set()
    if not path.exists():
        return tids
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        o = json.loads(line)
        if o.get("event") == "episode_done" and o.get("task_id"):
            tids.add(o["task_id"])
    return tids


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Baseline 361 tasks from dossier task.csv
    tasks_361: dict[str, dict] = {}
    with (DOSSIER_DIR / "dati/task.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            tasks_361[r["task_id"]] = r
    assert len(tasks_361) == 361

    # 2. E1 55 tasks (IDs only)
    e1_raw = json.loads((DOSSIER_DIR / "campioni/insieme_conferma.json").read_text(encoding="utf-8"))
    e1_ids = {t["task_id"] if isinstance(t, dict) else t for t in e1_raw["task"]}
    assert len(e1_ids) == 55

    # 3. Phase 3 sets (phase3_sets.json)
    p3 = json.loads((REPO_ROOT / "benchmarks/osworld/data/phase3_sets.json").read_text(encoding="utf-8"))["sets"]
    p3_sets: dict[str, set[str]] = {}
    for k, v in p3.items():
        raw_t = v.get("tasks") or []
        p3_sets[k] = {x["id"] if isinstance(x, dict) else str(x) for x in raw_t}

    # Check dossier exposure table (nb_H_esposizione.csv) if available
    dossier_exp_rows = []
    exp_csv = DOSSIER_DIR / "tabelle/nb_H_esposizione.csv"
    if exp_csv.exists():
        with exp_csv.open(encoding="utf-8") as f:
            dossier_exp_rows = list(csv.DictReader(f))

    # 4. Pilot, smoke, screenings, ARL audit
    pilot_proto = json.loads((PILOT_DIR / "protocol_frozen.json").read_text(encoding="utf-8"))
    pilot_ids = {t["task_id"] for t in pilot_proto["pilot_tasks"]}
    smoke_ids = {pilot_proto["smoke_runs"]["task_id"]}
    gen_scr_ids = load_manifest_tids(PILOT_DIR / "screening_block1_manifest.jsonl") | load_manifest_tids(PILOT_DIR / "screening_block2_manifest.jsonl")
    foc_scr_ids = load_manifest_tids(PILOT_DIR / "focused_screening_manifest.jsonl")
    arl_audit = json.loads((ARL_DIR / "audit_set_frozen.json").read_text(encoding="utf-8"))
    arl_calib_ids = {e["task_id"] for e in arl_audit["calibration"]}
    arl_verify_ids = {e["task_id"] for e in arl_audit["verification"]}

    # Also check protocol361img3_official presence (A0 runs on img3)
    img3_root = REPO_ROOT / "benchmarks/osworld/results/agent_computer_gpt6astra_max_codex01534_protocol361img3_official"
    img3_ids = {d.name for d in img3_root.iterdir() if d.is_dir()} if img3_root.exists() else set()

    # Classify each of the 361 tasks
    design_sets = p3_sets.get("classF", set()) | p3_sets.get("classP", set()) | p3_sets.get("infeasible", set()) | pilot_ids | smoke_ids | arl_calib_ids
    eval_sets = (
        p3_sets.get("controls", set())
        | p3_sets.get("heldoutH", set())
        | p3_sets.get("heldoutP", set())
        | p3_sets.get("heldoutPsat", set())
        | p3_sets.get("heldoutC", set())
        | p3_sets.get("heldoutCsat", set())
        | gen_scr_ids
        | foc_scr_ids
        | arl_verify_ids
    )

    rows = []
    status_counts = Counter()
    non_e1_status_counts = Counter()
    baseline_only_non_e1_by_app = Counter()
    baseline_only_non_e1_margin_by_app = Counter()

    for tid in sorted(tasks_361):
        tr = tasks_361[tid]
        app = tr["app"]
        valid_slots = int(tr["slot_validi"])
        succ = int(tr["success"])
        fail = int(tr["failure"])
        infeasible = int(tr["infattibile"])
        in_e1 = tid in e1_ids

        p3_tags = sorted(k for k, s in p3_sets.items() if tid in s)
        exp_tags = []
        if tid in pilot_ids: exp_tags.append("pilot_3arms")
        if tid in smoke_ids: exp_tags.append("smoke")
        if tid in gen_scr_ids: exp_tags.append("general_screening")
        if tid in foc_scr_ids: exp_tags.append("focused_screening")
        if tid in arl_calib_ids: exp_tags.append("arl_calib")
        if tid in arl_verify_ids: exp_tags.append("arl_verify")
        if tid in img3_ids: exp_tags.append("protocol361img3_A0")

        if tid in design_sets:
            status = "used_for_design"
        elif tid in eval_sets:
            status = "used_for_evaluation"
        elif valid_slots > 0:
            status = "baseline_only"
        else:
            status = "unexposed"

        status_counts[status] += 1
        if not in_e1:
            non_e1_status_counts[status] += 1
            if status == "baseline_only":
                baseline_only_non_e1_by_app[app] += 1
                if valid_slots > 0 and (succ / valid_slots) < 0.80:
                    baseline_only_non_e1_margin_by_app[app] += 1

        rows.append({
            "task_id": tid,
            "app": app,
            "infeasible_flag": infeasible,
            "baseline_valid_slots": valid_slots,
            "baseline_success": succ,
            "baseline_failure": fail,
            "baseline_profile": tr.get("profilo", ""),
            "in_E1_55": int(in_e1),
            "phase3_sets": ";".join(p3_tags),
            "post_baseline_usage": ";".join(exp_tags),
            "exposure_status": status,
        })

    csv_path = OUT_DIR / "exposure_registry_361.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # Check how many E1 tasks are in design/eval sets
    e1_status = Counter(r["exposure_status"] for r in rows if r["in_E1_55"] == 1)
    e1_in_p3 = sum(1 for r in rows if r["in_E1_55"] == 1 and r["phase3_sets"])
    e1_in_img3 = sum(1 for r in rows if r["in_E1_55"] == 1 and "protocol361img3_A0" in r["post_baseline_usage"])

    summary = {
        "total_tasks": 361,
        "exposure_status_all_361": dict(status_counts),
        "exposure_status_non_E1_306": dict(non_e1_status_counts),
        "exposure_status_E1_55": dict(e1_status),
        "E1_in_phase3_sets": e1_in_p3,
        "E1_in_protocol361img3_A0": e1_in_img3,
        "baseline_only_non_E1_total": non_e1_status_counts["baseline_only"],
        "baseline_only_non_E1_by_app": dict(baseline_only_non_e1_by_app),
        "baseline_only_non_E1_with_margin_lt80_total": sum(baseline_only_non_e1_margin_by_app.values()),
        "baseline_only_non_E1_with_margin_lt80_by_app": dict(baseline_only_non_e1_margin_by_app),
        "dossier_nb_H_esposizione": dossier_exp_rows,
    }
    (OUT_DIR / "exposure_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
