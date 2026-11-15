"""The rule that separates an official score from infrastructural validity. This script IS the rule.

Written and committed BEFORE being applied (like data/heldoutc_rule.py), because it decides which
runs count as evidence about the agent, and therefore the denominator of every pass rate. Deciding
that after seeing which runs it moves would not be a rule, it would be a result.

    .venv/bin/python -m benchmarks.osworld.data.inconclusive_rule     # print the rule and its hash

Why it exists (INC-2026-11-15-01). A Daytona sandbox that degrades AFTER the setup verification
leaves no mark the harness records: the agent reports it cannot reach the application and answers
[INFEASIBLE], the evaluator's getters then read nothing, and the official checker returns reward
0.00 with setup_error None. Three of the first stage-3 attempt's 69 runs were recorded as agent
FAILUREs on that path. A reward of 0.00 produced by getters that read nothing is not evidence about
the agent -- but neither is it evidence of the opposite, so it must become a third thing, not a
corrected verdict.

TWO INDEPENDENT AXES, NEVER MERGED
----------------------------------
1. THE OFFICIAL SCORE is whatever the official checker produced: `eval.json`'s verdict, reward and
   source, byte for byte. This rule NEVER overwrites it, never re-runs the checker, and never
   re-scores an existing attempt. A run that was FAILURE stays FAILURE on disk.
2. INFRASTRUCTURAL VALIDITY is recorded separately, in `result.json` under `infra_validity`, from
   read-only probes taken after the agent has finished and before scoring. It says whether the
   environment was still there, not whether the task was solved.

The classification below is a FUNCTION of the two. It is derived, reported, and used to choose a
denominator; it is not written over either axis.

WHAT IS DELIBERATELY NOT DONE
-----------------------------
* no automatic guest recovery: a dead sandbox is never restarted, repaired or resumed. The run is
  classified and left alone;
* no checker re-run: an attempt is never re-scored, with or without the patch;
* no retroactive relabelling: runs produced before this rule was frozen keep their records. They
  can be classified by the same predicates offline (results/_incidents/INC-2026-11-15-01/scan.py),
  which is a report, not an edit.

THE PROBES (read-only, fail closed)
-----------------------------------
`guest_reachable_after_agent` is the single decisive probe: one command through the controller
after the agent stops. It FAILS CLOSED -- an unreachable guest, an exception, or a controller/proxy
error body counts as not reachable, never as reachable. Nothing else about the guest is inspected,
and no state is changed.

Recorded next to it, for audit but NOT used by the classification:
* `final_screenshot_present`
* `artefact_capture_files` (the evaluator's own count)
* `expected_getters` (what the checker meant to read)

WHY EMPTY ARTEFACT CAPTURE IS NOT A CRITERION
---------------------------------------------
An agent that genuinely never created the file also leaves `files_captured: 0`. Treating an empty
capture as inconclusive would discard genuine agent failures wholesale and inflate every pass rate.
The B7 ambiguity ("the getters ran and wrote nothing: either the file was absent in the guest, or
retrieval failed silently") therefore STAYS OPEN and is not resolved by this rule. Only guest
reachability separates "the agent failed" from "the environment was gone".

THE CLASSIFICATION
------------------
    AGENT_EVIDENCE            guest reachable after the agent -> the official verdict counts as
                              evidence about the agent, whatever it says.
    INCONCLUSIVE_ENVIRONMENT  guest NOT reachable after the agent -> the official verdict is kept
                              verbatim but counts as evidence about NEITHER success nor failure.
                              Excluded from pass rates, reported as its own class, never dropped
                              silently.
    UNKNOWN                   the probe was not recorded at all (every run produced before this
                              rule). Reported as its own class; never silently folded into either.

THE REPETITION RULE FOR INCONCLUSIVE ATTEMPTS
---------------------------------------------
An attempt classified INCONCLUSIVE_ENVIRONMENT may be repeated at most MAX_REPEATS times, i.e. at
most MAX_REPEATS + 1 attempts for the same (task, run index). The repetition is a FRESH run with a
fresh sandbox -- never a repair of the old one.

* every attempt is recorded append-only; the inconclusive attempt's artefacts are PRESERVED, moved
  under `inconclusive/attempt_N/` inside the run directory, never overwritten;
* if every allowed attempt comes back inconclusive, the (task, run index) is reported as
  inconclusive and excluded from pass rates. It is never dropped, never retried further, and never
  replaced by a neighbouring run;
* the cap exists so that a systematically broken environment cannot be resampled until it yields
  a verdict, which would bias the score toward whatever the environment permits.

MAX_REPEATS = 1 -- one retry. Chosen before any data: an environment failure that recurs twice on
the same task is a property of the environment, not a flake, and resampling it further would be
selection.
"""
import hashlib
import json
from pathlib import Path

MAX_REPEATS = 1

AGENT_EVIDENCE = "AGENT_EVIDENCE"
INCONCLUSIVE_ENVIRONMENT = "INCONCLUSIVE_ENVIRONMENT"
UNKNOWN = "UNKNOWN"

#: Classes excluded from every pass rate, reported separately (core.reporting's convention).
EXCLUDED_FROM_PASS_RATE = (INCONCLUSIVE_ENVIRONMENT, UNKNOWN)


def classify(infra_validity):
    """The rule, as a function of the infrastructural-validity record alone.

    `infra_validity` is result.json's own field, or None for a run that predates the rule. The
    official verdict is deliberately NOT an input: a run is evidence about the agent, or it is
    not, independently of what it scored -- otherwise the class would depend on the outcome.
    """
    if not isinstance(infra_validity, dict):
        return UNKNOWN
    reachable = infra_validity.get("guest_reachable_after_agent")
    if reachable is True:
        return AGENT_EVIDENCE
    if reachable is False:
        return INCONCLUSIVE_ENVIRONMENT
    return UNKNOWN


def may_repeat(attempts_so_far, classes):
    """True when an inconclusive (task, run) may be attempted once more.

    `classes` are the classifications of the attempts already made, oldest first. A repetition is
    allowed only while every attempt so far was INCONCLUSIVE_ENVIRONMENT: as soon as one attempt
    is AGENT_EVIDENCE the run has its verdict and nothing is repeated.
    """
    if attempts_so_far > MAX_REPEATS:
        return False
    return bool(classes) and all(c == INCONCLUSIVE_ENVIRONMENT for c in classes)


def rule_hash():
    """sha256 of this file -- what the lock names, so the rule in force is identifiable."""
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def main():
    print(__doc__.strip())
    print()
    print(json.dumps({
        "max_repeats": MAX_REPEATS,
        "classes": [AGENT_EVIDENCE, INCONCLUSIVE_ENVIRONMENT, UNKNOWN],
        "excluded_from_pass_rate": list(EXCLUDED_FROM_PASS_RATE),
        "decisive_probe": "guest_reachable_after_agent (read-only, fails closed)",
        "not_criteria": ["artefact_capture_files", "final_screenshot_present", "official verdict"],
        "never": ["guest recovery", "checker re-run", "retroactive relabelling"],
        "rule_sha256": rule_hash(),
    }, indent=2))


if __name__ == "__main__":
    main()
