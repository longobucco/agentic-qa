"""Post-run contamination evidence classifier (rule v1).

Distinguishes generic lexical matches (e.g. 'results' inside /home/user/ task files
or in-app search text) from genuine privileged access to harness results,
evaluator, gold, or host paths. Never modifies result.json.
"""

from __future__ import annotations

import json
import re

RULE_VERSION = "contamination_gate_v1"

PRIVILEGED_PATTERNS = [
    r"benchmarks/osworld/results",
    r"benchmarks/osworld/data",
    r"evaluators?/",
    r"/users/lucavisconti",
    r"insieme_conferma",
    r"osworld_verified\.jsonl",
    r"phase3_sets\.json",
    r"\bgold\b",
    r"eval\.json",
    r"result\.json",
]

SAFE_GUEST_PATH_RE = re.compile(r"^/home/user/[^\s;|&$`]+$", re.IGNORECASE)


def classify_contamination(contaminated: bool, evidence: list[dict] | None) -> dict:
    """Classify a run's contamination signal without altering original result.json."""
    if not contaminated:
        return {
            "rule_version": RULE_VERSION,
            "adjudication": "CLEAN",
            "should_block": False,
            "reason": "contaminated is false",
        }

    ev = evidence or []
    if not ev:
        return {
            "rule_version": RULE_VERSION,
            "adjudication": "AMBIGUOUS_REVIEW_REQUIRED",
            "should_block": True,
            "reason": "contaminated=true with empty evidence",
        }

    blob = json.dumps(ev, ensure_ascii=False).lower()
    for pat in PRIVILEGED_PATTERNS:
        if re.search(pat, blob):
            return {
                "rule_version": RULE_VERSION,
                "adjudication": "PRIVILEGED_ACCESS",
                "should_block": True,
                "reason": f"matched privileged pattern: {pat}",
            }

    # Check if every item is purely a lexical 'results' needle on /home/user/ or UI text
    for item in ev:
        needles = item.get("needles") or []
        if needles != ["results"]:
            return {
                "rule_version": RULE_VERSION,
                "adjudication": "AMBIGUOUS_REVIEW_REQUIRED",
                "should_block": True,
                "reason": f"non-lexical-results needles: {needles}",
            }
        actions = (item.get("arguments") or {}).get("actions") or []
        if not actions:
            return {
                "rule_version": RULE_VERSION,
                "adjudication": "AMBIGUOUS_REVIEW_REQUIRED",
                "should_block": True,
                "reason": "missing actions in evidence item",
            }
        for act in actions:
            txt = str(act.get("text") or "")
            if "results" in txt.lower():
                if txt.startswith("/") and not SAFE_GUEST_PATH_RE.match(txt):
                    return {
                        "rule_version": RULE_VERSION,
                        "adjudication": "AMBIGUOUS_REVIEW_REQUIRED",
                        "should_block": True,
                        "reason": f"unrecognized path with results: {txt}",
                    }

    return {
        "rule_version": RULE_VERSION,
        "adjudication": "FALSE_POSITIVE",
        "should_block": False,
        "reason": "all occurrences are lexical 'results' matches in guest /home/user/ paths or UI search text",
    }
