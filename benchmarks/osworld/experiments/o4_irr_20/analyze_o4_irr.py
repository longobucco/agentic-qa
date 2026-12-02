#!/usr/bin/env python3
"""
O4 Inter-Rater Reliability (IRR) Analysis Script.

Reads:
  - Completed user annotation CSV: O4_ANNOTATION_FORM.csv
  - Sealed first-annotator key:    FIRST_ANNOTATOR_LABELS_SEALED.json

Computes (separately for Version A [no checker] and Version B [with checker],
plus intra-rater shift A -> B):
  - Raw percentage agreement (%)
  - Unweighted Cohen's kappa with 95% percentile bootstrap CI (10,000 resamples, seed=20261202)
  - 4x4 confusion matrix over {agente, ambiente, evaluator, task}
  - Per-category agreement / recall / precision
  - Full case-level comparison table with free-text sottocategoria

Outputs:
  - O4_IRR_REPORT.md
  - o4_irr_summary.json
"""
from __future__ import annotations

import collections
import csv
import json
import pathlib
import random
from datetime import datetime, timezone

O4_DIR = pathlib.Path(__file__).resolve().parent
FORM_CSV = O4_DIR / "O4_ANNOTATION_FORM.csv"
SEALED_JSON = O4_DIR / "FIRST_ANNOTATOR_LABELS_SEALED.json"
REPORT_MD = O4_DIR / "O4_IRR_REPORT.md"
SUMMARY_JSON = O4_DIR / "o4_irr_summary.json"

CATEGORIES = ("agente", "ambiente", "evaluator", "task")
BOOT_RESAMPLES = 10000
BOOT_SEED = 20261202


def cohens_kappa(y1: list[str], y2: list[str], labels=CATEGORIES) -> float:
    n = len(y1)
    if n == 0:
        return 0.0
    po = sum(1 for a, b in zip(y1, y2) if a == b) / n
    c1 = collections.Counter(y1)
    c2 = collections.Counter(y2)
    pe = sum((c1[k] / n) * (c2[k] / n) for k in labels)
    if abs(1.0 - pe) < 1e-12:
        return 1.0 if abs(po - 1.0) < 1e-12 else 0.0
    return (po - pe) / (1.0 - pe)


def eval_pair(y_ref: list[str], y_rater: list[str], seed: int = BOOT_SEED) -> dict:
    n = len(y_ref)
    agree = sum(1 for a, b in zip(y_ref, y_rater) if a == b)
    pct = agree / n if n else 0.0
    kappa = cohens_kappa(y_ref, y_rater)

    rng = random.Random(seed)
    pairs = list(zip(y_ref, y_rater))
    boot_kappas = []
    boot_pcts = []
    for _ in range(BOOT_RESAMPLES):
        samp = rng.choices(pairs, k=n)
        s1 = [p[0] for p in samp]
        s2 = [p[1] for p in samp]
        boot_kappas.append(cohens_kappa(s1, s2))
        boot_pcts.append(sum(1 for a, b in samp if a == b) / n)
    boot_kappas.sort()
    boot_pcts.sort()

    cm = {r: {c: 0 for c in CATEGORIES} for r in CATEGORIES}
    for a, b in pairs:
        if a in cm and b in cm[a]:
            cm[a][b] += 1

    return {
        "n": n,
        "agree_count": agree,
        "pct_agreement": round(pct * 100.0, 2),
        "pct_boot_ci95": [round(boot_pcts[250] * 100.0, 2), round(boot_pcts[9750] * 100.0, 2)],
        "cohens_kappa": round(kappa, 4),
        "kappa_boot_ci95": [round(boot_kappas[250], 4), round(boot_kappas[9750], 4)],
        "confusion_matrix_ref_rows_rater_cols": cm,
    }


def main() -> int:
    sealed = json.loads(SEALED_JSON.read_text(encoding="utf-8"))
    ref_by_cid = {r["case_id"]: r for r in sealed["labels"]}

    rows = []
    with FORM_CSV.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append(r)

    assert len(rows) == 20, f"Expected 20 rows in {FORM_CSV}, got {len(rows)}"

    y_ref, y_a, y_b = [], [], []
    missing_a, missing_b, invalid_vals = [], [], []
    for r in rows:
        cid = r["case_id"].strip()
        ca = r["cat_version_A"].strip().lower()
        cb = r["cat_version_B"].strip().lower()
        if not ca:
            missing_a.append(cid)
        elif ca not in CATEGORIES:
            invalid_vals.append((cid, "A", ca))
        if not cb:
            missing_b.append(cid)
        elif cb not in CATEGORIES:
            invalid_vals.append((cid, "B", cb))
        y_ref.append(ref_by_cid[cid]["first_annotator_category"])
        y_a.append(ca)
        y_b.append(cb)

    if missing_a or missing_b or invalid_vals:
        print(f"INCOMPLETE OR INVALID FORM: missing_A={missing_a}, missing_B={missing_b}, invalid={invalid_vals}")
        return 2

    res_a = eval_pair(y_ref, y_a, seed=BOOT_SEED)
    res_b = eval_pair(y_ref, y_b, seed=BOOT_SEED + 1)
    res_ab = eval_pair(y_a, y_b, seed=BOOT_SEED + 2)

    shifts = [
        {
            "case_id": r["case_id"],
            "task_id": r["task_id"][:8],
            "app": r["app"],
            "ref": ref_by_cid[r["case_id"]]["first_annotator_category"],
            "ver_A": r["cat_version_A"].strip().lower(),
            "ver_B": r["cat_version_B"].strip().lower(),
            "sub_A": r["sottocategoria_A"].strip(),
            "sub_B": r["sottocategoria_B"].strip(),
        }
        for r in rows
    ]

    summary = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "n_cases": 20,
        "bootstrap_resamples": BOOT_RESAMPLES,
        "bootstrap_seed": BOOT_SEED,
        "version_A_no_checker_vs_first_annotator": res_a,
        "version_B_with_checker_vs_first_annotator": res_b,
        "intra_rater_A_vs_B": res_ab,
        "case_level": shifts,
    }
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def cm_md(cm: dict) -> list[str]:
        out = [
            "| First Annotator \\\\ Second Annotator | `agente` | `ambiente` | `evaluator` | `task` |",
            "|---|---:|---:|---:|---:|",
        ]
        for r in CATEGORIES:
            out.append(f"| `{r}` | {cm[r]['agente']} | {cm[r]['ambiente']} | {cm[r]['evaluator']} | {cm[r]['task']} |")
        return out

    lines = [
        "# O4 Inter-Rater Reliability (IRR) Report (n = 20 Stratified Failure Cases)",
        "",
        f"- **Generated (UTC)**: `{summary['generated_utc']}`",
        f"- **Bootstrap**: `{BOOT_RESAMPLES}` resamples (`seed = {BOOT_SEED}`)",
        "",
        "## 1. Agreement Summary",
        "",
        "| Comparison | Exact Agreement | 95% Bootstrap CI (%) | Cohen's $\\kappa$ | 95% Bootstrap CI ($\\kappa$) |",
        "|---|---:|---|---:|---|",
        f"| **Version A (no checker) vs First Annotator** | `{res_a['agree_count']}/20` (`{res_a['pct_agreement']:.1f}%`) | `[{res_a['pct_boot_ci95'][0]:.1f}%, {res_a['pct_boot_ci95'][1]:.1f}%]` | **`{res_a['cohens_kappa']:.4f}`** | `[{res_a['kappa_boot_ci95'][0]:.4f}, {res_a['kappa_boot_ci95'][1]:.4f}]` |",
        f"| **Version B (with checker) vs First Annotator** | `{res_b['agree_count']}/20` (`{res_b['pct_agreement']:.1f}%`) | `[{res_b['pct_boot_ci95'][0]:.1f}%, {res_b['pct_boot_ci95'][1]:.1f}%]` | **`{res_b['cohens_kappa']:.4f}`** | `[{res_b['kappa_boot_ci95'][0]:.4f}, {res_b['kappa_boot_ci95'][1]:.4f}]` |",
        f"| **Intra-rater Version A vs Version B** | `{res_ab['agree_count']}/20` (`{res_ab['pct_agreement']:.1f}%`) | `[{res_ab['pct_boot_ci95'][0]:.1f}%, {res_ab['pct_boot_ci95'][1]:.1f}%]` | `{res_ab['cohens_kappa']:.4f}` | `[{res_ab['kappa_boot_ci95'][0]:.4f}, {res_ab['kappa_boot_ci95'][1]:.4f}]` |",
        "",
        "## 2. Confusion Matrix — Version A (No Checker)",
        "",
        *cm_md(res_a["confusion_matrix_ref_rows_rater_cols"]),
        "",
        "## 3. Confusion Matrix — Version B (With Checker)",
        "",
        *cm_md(res_b["confusion_matrix_ref_rows_rater_cols"]),
        "",
        "## 4. Case-by-Case Comparison",
        "",
        "| Case | Task | App | 1st Annotator | Ver A | Ver B | Sottocategoria A | Sottocategoria B |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for s in shifts:
        lines.append(
            f"| `{s['case_id']}` | `{s['task_id']}` | `{s['app']}` | `{s['ref']}` | `{s['ver_A']}` | `{s['ver_B']}` | {s['sub_A']} | {s['sub_B']} |"
        )
    lines.append("")
    REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"A": res_a, "B": res_b, "A_vs_B": res_ab}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
