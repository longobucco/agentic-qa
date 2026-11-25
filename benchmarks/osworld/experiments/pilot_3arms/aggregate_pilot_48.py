#!/usr/bin/env python3
"""Reproducible offline aggregator for the 48-run 3-arm pilot."""

from __future__ import annotations

import json
import pathlib
from collections import defaultdict

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
BASE = REPO_ROOT / "benchmarks/osworld/results"
SCHED_PATH = REPO_ROOT / "benchmarks/osworld/experiments/pilot_3arms/tranche1_schedule.json"

ARMS = {
    "A0-pkgfix3": "agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_official",
    "Spec-Anchor": "agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_specanchor_official",
    "RO-ACI": "agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_roaci_official",
}


def main() -> None:
    sched = json.loads(SCHED_PATH.read_text())
    tasks = [(b["task_id"], b["group"], b["app"], b["role"]) for b in sched["blocks"]]

    rows = []
    for rep in (1, 2):
        for tid, grp, app, role in tasks:
            for arm, sysname in ARMS.items():
                d = BASE / sysname / tid / f"run_{rep}"
                r = json.loads((d / "result.json").read_text())
                e = json.loads((d / "eval.json").read_text()) if (d / "eval.json").exists() else {}
                valid = (
                    (r.get("infra_validity") or {}).get("evidence_class") == "AGENT_EVIDENCE"
                    and not r.get("contaminated")
                    and e.get("verdict") in ("SUCCESS", "FAILURE")
                )
                rows.append({
                    "rep": rep,
                    "task_id": tid,
                    "group": grp,
                    "app": app,
                    "arm": arm,
                    "valid": valid,
                    "verdict": e.get("verdict"),
                    "reward": e.get("reward"),
                    "cost": float(r.get("agent_estimated_api_cost_usd") or 0.0),
                    "steps": int(r.get("agent_steps_used") or 0),
                    "errors": r.get("agent_errors") or [],
                })

    print("TOTAL_ROWS:", len(rows), "VALID:", sum(x["valid"] for x in rows), "INVALID:", sum(not x["valid"] for x in rows))
    for arm in ARMS:
        sub = [x for x in rows if x["arm"] == arm]
        val = [x for x in sub if x["valid"]]
        tgt_val = [x for x in val if x["group"] == "target"]
        snt = [x for x in sub if x["group"] == "sentinel"]
        tot = sum(x["cost"] for x in sub)
        vtot = sum(x["cost"] for x in val)
        print(
            "%s: all=$%.6f (n=%d, mean=$%.6f) | valid=$%.6f (n=%d, mean=$%.6f) | tgt_valid_mean=$%.6f (n=%d) | snt_mean=$%.6f (n=%d)"
            % (
                arm, tot, len(sub), tot / len(sub),
                vtot, len(val), vtot / len(val),
                sum(x["cost"] for x in tgt_val) / len(tgt_val), len(tgt_val),
                sum(x["cost"] for x in snt) / len(snt), len(snt),
            )
        )

    by_pair = defaultdict(dict)
    for x in rows:
        if x["group"] == "target":
            by_pair[(x["task_id"], x["rep"])][x["arm"]] = x
    comp_pairs = [k for k, v in by_pair.items() if v["A0-pkgfix3"]["valid"]]
    print("COMPARABLE_TARGET_PAIRS:", len(comp_pairs))
    for arm in ARMS:
        c = sum(by_pair[k][arm]["cost"] for k in comp_pairs)
        print("  %s on %d comparable pairs: total=$%.6f, mean=$%.6f" % (arm, len(comp_pairs), c, c / len(comp_pairs)))

    errs = [(x["rep"], x["task_id"][:8], x["arm"], x["errors"]) for x in rows if x["errors"]]
    print("EPISODES_WITH_AGENT_ERRORS:", errs)


if __name__ == "__main__":
    main()
