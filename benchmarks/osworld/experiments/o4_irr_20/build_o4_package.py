#!/usr/bin/env python3
"""
Build the O4 Inter-Rater Reliability (IRR) Failure-Audit Package (20 cases).

Strictly offline: zero model runs, zero modifications to frozen files.
- Source dossier: benchmarks/osworld/campaign_analysis/astra_ledger.json
- Stratification: 20 failure cases stratified by coarse dossier category
  (agente=6, ambiente=6, evaluator=5, task=3) and maximally diversified across apps,
  with declared seed = 20261202, shuffled presentation order (O4-01 .. O4-20).
- Outputs:
    1. O4_CASES_VERSION_A_NO_CHECKER.md  (instruction + synthetic trajectory + verdict, NO checker info)
    2. O4_CASES_VERSION_B_WITH_CHECKER.md (Version A + official evaluator spec, eval.json reason, eval_state)
    3. O4_ANNOTATION_FORM.csv            (blank annotation sheet, shuffled, NO first-annotator labels)
    4. o4_sample_manifest_frozen.json    (seed, stratification counts, case_id -> task_id/app/run_dir; NO labels)
    5. FIRST_ANNOTATOR_LABELS_SEALED.json (SEPARATE sealed file — DO NOT OPEN before annotating)
"""
from __future__ import annotations

import collections
import csv
import json
import pathlib
import random
from datetime import datetime, timezone

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
O4_DIR = pathlib.Path(__file__).resolve().parent
LEDGER_PATH = REPO_ROOT / "benchmarks/osworld/campaign_analysis/astra_ledger.json"
TASKS_JSONL = REPO_ROOT / "benchmarks/osworld/data/osworld_verified.jsonl"
RESULTS_ROOT = REPO_ROOT / "benchmarks/osworld/results"

SEED = 20261202
TARGET_QUOTAS = {
    "agente": 6,
    "ambiente": 6,
    "evaluator": 5,
    "task": 3,
}

# Deterministic preference order for selecting a representative local FAILURE run
TREE_PREFERENCE = [
    "agent_computer_gpt6astra_max_codex01534_protocol361img3_official",
    "agent_computer_gpt6astra_max_codex01534_pkgfix3c_official",
    "agent_computer_gpt6astra_max_codex01534_pkgfix3d_official",
    "agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_official",
    "agent_computer_gpt6astra_max_codex01534_pkgfix3c_a0cleanh1_official",
    "agent_computer_gpt6astra_max_codex01534_pkgfix3d_e1card2_official",
]


def map_dossier_category(kind: str) -> str | None:
    k = kind.upper()
    if k == "NOT-A-FAILURE":
        return None
    if k.startswith("CHECKER"):
        return "evaluator"
    if k.startswith("SPEC") or "SPEC-AMBIGUITY" in k:
        return "task"
    if k.startswith("ENV") or k.startswith("INFRA") or k.startswith("HARNESS"):
        return "ambiente"
    if k.startswith("AGENT"):
        return "agente"
    return None


def find_local_failure_run(task8: str) -> pathlib.Path | None:
    preferred_roots = [RESULTS_ROOT / name for name in TREE_PREFERENCE if (RESULTS_ROOT / name).is_dir()]
    other_roots = sorted(
        p for p in RESULTS_ROOT.iterdir()
        if p.is_dir() and "nullagent" not in p.name and p not in preferred_roots
    )
    for root in preferred_roots + other_roots:
        for td in sorted(root.glob(f"{task8}*")):
            if not td.is_dir():
                continue
            for rd in sorted(td.glob("run_*")):
                evp = rd / "eval.json"
                if not evp.exists():
                    continue
                try:
                    if json.loads(evp.read_text(encoding="utf-8")).get("verdict") == "FAILURE":
                        return rd
                except Exception:
                    continue
    return None


def load_tasks_by_id() -> dict[str, dict]:
    out = {}
    with TASKS_JSONL.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                t = json.loads(line)
                out[t["id"]] = t
    return out


def summarize_trajectory(run_dir: pathlib.Path, res: dict) -> str:
    """Build a concise, neutral, checker-free synthetic trajectory from tool_audit + agent_output."""
    ta_path = run_dir / "tool_audit.json"
    out_path = run_dir / "agent_output.txt"
    lines = []
    steps_used = res.get("agent_steps_used")
    answer = res.get("answer")
    lines.append(f"- **Steps used**: `{steps_used}` | **Final answer token**: `{answer}`")

    if ta_path.exists():
        ta = json.loads(ta_path.read_text(encoding="utf-8"))
        started = [tc for tc in ta.get("tool_calls", []) if tc.get("event") == "item.started"]
        action_counts: collections.Counter = collections.Counter()
        key_events: list[str] = []
        for idx, tc in enumerate(started, 1):
            tname = tc.get("type", "tool")
            args = tc.get("arguments") or {}
            if tname != "computer":
                action_counts[tname] += 1
                key_events.append(f"  {idx}. `{tname}`({json.dumps(args, ensure_ascii=False)[:140]})")
                continue
            subs = args["actions"] if isinstance(args.get("actions"), list) else [args]
            sub_desc = []
            for s in subs:
                act = s.get("action", "?")
                action_counts[act] += 1
                if act == "type":
                    txt = str(s.get("text", "")).replace("\n", "\\n")
                    sub_desc.append(f"type({txt[:90]!r})")
                elif act == "key":
                    sub_desc.append(f"key({s.get('text')!r})")
                elif act in ("left_click", "double_click", "right_click", "middle_click"):
                    sub_desc.append(f"{act}@{s.get('coordinate')}")
                elif act == "scroll":
                    sub_desc.append(f"scroll({s.get('scroll_direction')},{s.get('scroll_amount')})")
                elif act != "screenshot":
                    sub_desc.append(act)
            if sub_desc:
                key_events.append(f"  {idx}. " + " -> ".join(sub_desc[:4]) + (" ..." if len(sub_desc) > 4 else ""))
        lines.append(f"- **Tool call summary (`{len(started)}` calls)**: `{dict(action_counts.most_common())}`")
        if key_events:
            # Show first 6 and last 6 non-screenshot action groups if long
            if len(key_events) <= 14:
                shown = key_events
            else:
                shown = key_events[:7] + [f"  ... ({len(key_events) - 14} intermediate action groups omitted) ..."] + key_events[-7:]
            lines.append("- **Key chronological actions**:")
            lines.extend(shown)
    else:
        lines.append("- **Tool call summary**: *(tool_audit.json not present in this run directory)*")

    if out_path.exists():
        txt = out_path.read_text(encoding="utf-8").strip()
        if txt:
            excerpt = txt.replace("\n", " ")[:450]
            lines.append(f"- **Agent final message excerpt**: > {excerpt}")
    return "\n".join(lines)


def main() -> int:
    ledger = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
    tasks_by_id = load_tasks_by_id()

    # Build candidate pool per coarse category
    pool_by_cat: dict[str, list[dict]] = collections.defaultdict(list)
    for t8, info in sorted(ledger.items()):
        cat = map_dossier_category(info.get("kind", ""))
        if cat is None:
            continue
        rd = find_local_failure_run(t8)
        if rd is None:
            continue
        res = json.loads((rd / "result.json").read_text(encoding="utf-8"))
        tid = res["id"]
        pool_by_cat[cat].append(
            {
                "task8": t8,
                "task_id": tid,
                "app": info.get("bucket") or res.get("bucket") or "unknown",
                "first_annotator_category": cat,
                "first_annotator_raw_kind": info.get("kind"),
                "first_annotator_certainty": info.get("certainty"),
                "run_dir": str(rd.relative_to(REPO_ROOT)),
            }
        )

    rng = random.Random(SEED)
    selected: list[dict] = []
    used_tids: set[str] = set()

    # Stratified by category, round-robin by app inside each category to maximize app diversity
    for cat in ("task", "evaluator", "agente", "ambiente"):
        quota = TARGET_QUOTAS[cat]
        cands = [c for c in pool_by_cat[cat] if c["task_id"] not in used_tids]
        assert len(cands) >= quota, f"Insufficient candidates for {cat}: {len(cands)} < {quota}"

        by_app: dict[str, list[dict]] = collections.defaultdict(list)
        for c in cands:
            by_app[c["app"]].append(c)
        for app_list in by_app.values():
            rng.shuffle(app_list)

        app_order = sorted(by_app.keys())
        rng.shuffle(app_order)

        picked: list[dict] = []
        while len(picked) < quota:
            progressed = False
            for app in app_order:
                if by_app[app] and len(picked) < quota:
                    item = by_app[app].pop(0)
                    picked.append(item)
                    used_tids.add(item["task_id"])
                    progressed = True
            if not progressed:
                break
        selected.extend(picked)

    assert len(selected) == 20
    # Shuffle final presentation order so category/app order is completely blinded
    rng.shuffle(selected)

    now_utc = datetime.now(timezone.utc).isoformat()
    verA_lines = [
        "# O4 Inter-Rater Reliability Packet — Version A (BLINDED: NO Checker Information)",
        "",
        f"- **Generated (UTC)**: `{now_utc}`",
        f"- **Sampling seed**: `{SEED}` (`20` failure cases, shuffled order `O4-01`–`O4-20`, stratified by dossier category and app)",
        "- **Instructions**: Annotate **Version A FIRST** using `O4_CODEBOOK.md` (`agente`, `ambiente`, `evaluator`, `task` + free-text `sottocategoria`) into `O4_ANNOTATION_FORM.csv` (`cat_version_A`, `sottocategoria_A`) BEFORE opening Version B. First-annotator labels are NOT included here.",
        "",
    ]
    verB_lines = [
        "# O4 Inter-Rater Reliability Packet — Version B (WITH Official Checker Information)",
        "",
        f"- **Generated (UTC)**: `{now_utc}`",
        f"- **Sampling seed**: `{SEED}` (`20` failure cases, same order `O4-01`–`O4-20`)",
        "- **Instructions**: Open **AFTER** completing Version A. Record your updated/confirmed classification into `O4_ANNOTATION_FORM.csv` (`cat_version_B`, `sottocategoria_B`). First-annotator labels remain sealed in `FIRST_ANNOTATOR_LABELS_SEALED.json`.",
        "",
    ]

    csv_rows = []
    manifest_cases = []
    sealed_labels = []

    for idx, item in enumerate(selected, 1):
        cid = f"O4-{idx:02d}"
        tid = item["task_id"]
        rd = REPO_ROOT / item["run_dir"]
        res = json.loads((rd / "result.json").read_text(encoding="utf-8"))
        ev = json.loads((rd / "eval.json").read_text(encoding="utf-8"))
        task_spec = tasks_by_id.get(tid, {})
        instruction = task_spec.get("instruction") or res.get("instruction") or ""
        traj = summarize_trajectory(rd, res)

        common_block = [
            f"## {cid} — `{tid[:8]}` (`{item['app']}`)",
            "",
            f"- **Task ID**: `{tid}` | **App**: `{item['app']}` | **Official Verdict**: `{ev.get('verdict')}`",
            f"- **Run path**: `{item['run_dir']}`",
            f"- **Task Instruction**:",
            f"  > {instruction}",
            "",
            "### Synthetic Trajectory",
            traj,
            "",
        ]
        verA_lines.extend(common_block)
        verA_lines.append("---")
        verA_lines.append("")

        verB_lines.extend(common_block)
        evaluator_spec = task_spec.get("evaluator") or {}
        eval_state = res.get("eval_state")
        eval_state_str = json.dumps(eval_state, ensure_ascii=False)[:400] if eval_state is not None else "null"
        verB_lines.extend(
            [
                "### Official Evaluator / Checker Information (Version B Only)",
                f"- **Evaluator `func`**: `{evaluator_spec.get('func')}`",
                f"- **Evaluator `result` spec**: `{json.dumps(evaluator_spec.get('result'), ensure_ascii=False)[:350]}`",
                f"- **Evaluator `expected` spec**: `{json.dumps(evaluator_spec.get('expected'), ensure_ascii=False)[:350]}`",
                f"- **Evaluator `options`**: `{json.dumps(evaluator_spec.get('options'), ensure_ascii=False)[:250]}`",
                f"- **`eval.json` verdict / score / reason**: `{ev.get('verdict')}` / `{ev.get('score')}` / `{ev.get('reason')}`",
                f"- **Captured `eval_state`**: `{eval_state_str}`",
                "",
                "---",
                "",
            ]
        )

        csv_rows.append(
            {
                "case_id": cid,
                "task_id": tid,
                "app": item["app"],
                "cat_version_A": "",
                "sottocategoria_A": "",
                "cat_version_B": "",
                "sottocategoria_B": "",
                "note": "",
            }
        )
        manifest_cases.append(
            {
                "case_id": cid,
                "task_id": tid,
                "app": item["app"],
                "run_dir": item["run_dir"],
            }
        )
        sealed_labels.append(
            {
                "case_id": cid,
                "task_id": tid,
                "app": item["app"],
                "first_annotator_category": item["first_annotator_category"],
                "first_annotator_raw_kind": item["first_annotator_raw_kind"],
                "first_annotator_certainty": item["first_annotator_certainty"],
                "run_dir": item["run_dir"],
            }
        )

    (O4_DIR / "O4_CASES_VERSION_A_NO_CHECKER.md").write_text("\n".join(verA_lines) + "\n", encoding="utf-8")
    (O4_DIR / "O4_CASES_VERSION_B_WITH_CHECKER.md").write_text("\n".join(verB_lines) + "\n", encoding="utf-8")

    with (O4_DIR / "O4_ANNOTATION_FORM.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["case_id", "task_id", "app", "cat_version_A", "sottocategoria_A", "cat_version_B", "sottocategoria_B", "note"],
        )
        w.writeheader()
        w.writerows(csv_rows)

    (O4_DIR / "o4_sample_manifest_frozen.json").write_text(
        json.dumps(
            {
                "generated_utc": now_utc,
                "seed": SEED,
                "n_cases": len(manifest_cases),
                "stratum_quotas_hidden_in_form": TARGET_QUOTAS,
                "app_counts": dict(collections.Counter(c["app"] for c in manifest_cases)),
                "cases": manifest_cases,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    (O4_DIR / "FIRST_ANNOTATOR_LABELS_SEALED.json").write_text(
        json.dumps(
            {
                "WARNING": "DO NOT OPEN BEFORE COMPLETING O4_ANNOTATION_FORM.csv (BOTH VERSION A AND VERSION B)",
                "generated_utc": now_utc,
                "seed": SEED,
                "source_dossier": "benchmarks/osworld/campaign_analysis/astra_ledger.json",
                "labels": sealed_labels,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print("Generated O4 package: n=20, apps=", dict(collections.Counter(c["app"] for c in manifest_cases)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
