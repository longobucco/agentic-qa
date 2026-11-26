#!/usr/bin/env python3
"""Offline final closure analysis for discordant pairs and cost breakdown."""

from __future__ import annotations

import json
import pathlib
from collections import defaultdict
from benchmarks.osworld.experiments.pilot_3arms.spec_anchor_audit import parse_spec_anchor_run

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
BASE = REPO_ROOT / "benchmarks/osworld/results"
ARMS = {
    "A0-pkgfix3": "agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_official",
    "Spec-Anchor": "agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_specanchor_official",
}


def main() -> None:
    m = REPO_ROOT / "benchmarks/osworld/experiments/pilot_3arms/focused_screening_manifest.jsonl"
    eps = [json.loads(l) for l in m.read_text().splitlines() if l.strip() and json.loads(l).get("event") == "episode_done"]
    by_t = defaultdict(dict)
    for e in eps:
        by_t[e["sample_index"]][e["arm"]] = e

    print("=== 9 DISCORDANT PAIRS ===")
    for idx in sorted(by_t):
        a0, sp = by_t[idx]["A0-pkgfix3"], by_t[idx]["Spec-Anchor"]
        if a0["verdict"] != sp["verdict"]:
            kind = "RECOVERY" if sp["verdict"] == "SUCCESS" else "REGRESSION"
            tid = a0["task_id"]
            d0 = BASE / ARMS["A0-pkgfix3"] / tid / "run_1"
            ds = BASE / ARMS["Spec-Anchor"] / tid / "run_1"
            e0 = json.loads((d0 / "eval.json").read_text())
            es = json.loads((ds / "eval.json").read_text())
            au = parse_spec_anchor_run(ds)
            print("[%s] idx=%d %s (%s, %s)" % (kind, idx, tid[:8], a0["app"], a0["stratum"]))
            print("  A0:   %s r=%s st=%s $%.2f reason=%s" % (a0["verdict"], e0.get("reward"), a0["steps_used"], a0.get("api_cost_usd") or 0.0, e0.get("reason")))
            print("  Spec: %s r=%s st=%s $%.2f reason=%s contract=%s check=%s ro_post=%s" % (
                sp["verdict"], es.get("reward"), sp["steps_used"], sp.get("api_cost_usd") or 0.0, es.get("reason"),
                au["has_explicit_task_contract"], au["has_explicit_spec_check"], au["readonly_checks_after_last_mutation"],
            ))

    print("\n=== TOP COST DRIVERS (+58.00% = +$8.9469) ===")
    diffs = []
    for idx in sorted(by_t):
        a0, sp = by_t[idx]["A0-pkgfix3"], by_t[idx]["Spec-Anchor"]
        c0, cs = float(a0["api_cost_usd"] or 0), float(sp["api_cost_usd"] or 0)
        diffs.append((cs - c0, idx, a0["task_id"][:8], a0["app"], a0["stratum"], c0, cs, a0["steps_used"], sp["steps_used"], a0["wall_s"], sp["wall_s"]))
    for d, idx, tid, app, st, c0, cs, s0, ss, w0, ws in sorted(diffs, reverse=True)[:5]:
        print("  idx=%2d %s (%s, %s): diff=$%+.2f | A0=$%.2f (%dst, %.0fs) -> Spec=$%.2f (%dst, %.0fs)" % (idx, tid, app, st, d, c0, s0, w0, cs, ss, ws))


if __name__ == "__main__":
    main()
