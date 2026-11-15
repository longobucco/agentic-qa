"""Generator of the X22 campaign lock: what the confirmatory campaign is allowed to run and how it
will be analysed, written down before it runs.

    .venv/bin/python -m benchmarks.osworld.x22_lock --write

Committed before being applied, like data/heldoutc_rule.py, so the analysis strata of stage 3
cannot have been chosen on the results. Gate A (gates/contract.py) refuses to launch anything this
lock does not declare; Gate C (gates/sequential.py) reads its look schedule and boundaries.

The three strata of stage 3 are the point of the file. The population screen is run on all 361
tasks, but the *primary* analysis is restricted to the tasks that could not have informed any arm:

  primary_out_of_sample -- in no Phase 3 set, and the 8-hex id prefix appears in none of the
                           documents that wrote the arms (ASTRA_ANALYSIS, ASTRA_IMPROVEMENT_
                           RESEARCH, FINDINGS, BUG_REGISTER, astra_ledger). This is the
                           pre-registered primary.
  never_cited           -- additionally absent from every log and register, i.e. never named
                           anywhere. The strictest sensitivity analysis.
  all361                -- the whole population. The other sensitivity analysis.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

from benchmarks.osworld import arms, config, phase3
from benchmarks.osworld.data import inconclusive_rule
from benchmarks.osworld.runners.common import OBSERVATION_SURFACES, observation_surface

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCK = HERE / "x22_campaign_lock.json"
POPULATION = ROOT / "scripts" / "g_protocol361_ids.txt"

TAG = "phase3-confirmatory-d-frozen"   # C2: a NEW tag, never a move of the old one
SUFFIX = "pkgfix3d"
EVALUATOR_COMMIT = "091f5ef1d5544bc74953c77875d5feb5bed30108"

# Documents that wrote the arms: the failure analysis and the register the card texts were
# distilled from. A task named here could have informed an arm, so it is out of the primary.
ARM_DOCS = (
    "benchmarks/osworld/campaign_analysis/ASTRA_ANALYSIS.md",
    "benchmarks/osworld/campaign_analysis/ASTRA_IMPROVEMENT_RESEARCH.md",
    "benchmarks/osworld/campaign_analysis/FINDINGS.md",
    "benchmarks/osworld/campaign_analysis/BUG_REGISTER.md",
    "benchmarks/osworld/campaign_analysis/astra_ledger.json",
)
# Everything else that merely mentions a task (experiment log, research log, audits, the proposal).
LOG_DOCS = (
    "benchmarks/osworld/campaign_analysis/EXPERIMENTS.md",
    "benchmarks/osworld/campaign_analysis/RESEARCH_LOG.md",
    "benchmarks/osworld/campaign_analysis/SUMMARY.md",
    "benchmarks/osworld/campaign_analysis/METHODOLOGY.md",
    "benchmarks/osworld/campaign_analysis/F1_ASTRA_SHEETS.md",
    "benchmarks/osworld/campaign_analysis/F1_SONNET_STEPCAP_AUDIT.md",
    "docs/2026-11-12_harness_astra_proposta.md",
)
_ID8 = re.compile(r"\b([0-9a-f]{8})\b")

AMENDMENTS = [
   {
        "n": 1, "on": "2026-11-12",
        "made_before": "any X22 run existed and any look boundary was frozen",
        "change": ("the primary stratum of stage 3 becomes `out_of_design` (the population minus "
                   "the tasks of a Phase 3 set, 219 tasks) instead of `primary_out_of_sample` "
                   "(134); the latter and `never_cited` stay as pre-registered sensitivities."),
        "why": ("E7's power calculation came out at zero, and the reason is a selection the first "
                "stratum definition had not accounted for: tasks get cited in a failure analysis "
                "BECAUSE they failed, so excluding cited tasks excludes the failures. Of the 134 "
                "tasks of `primary_out_of_sample` with reference data, 43 of 68 are saturated and "
                "only 37% have any room; of `never_cited`, 24 of 25. Neither can show an effect."),
        "justification": ("excluding a task because an analysis document names it is only "
                          "necessary if the arm text carries task-specific content. It does not: "
                          "checked mechanically on all five arms, none contains a task id or any "
                          "task instruction (test_arm_text_is_generic). The cards were written "
                          "from patterns -- settings are reachable from a terminal; results are "
                          "read from files -- not from facts about individual tasks, so the "
                          "out-of-sample unit is the task family, and a task merely described in "
                          "an analysis is not a task the arm was tuned on. Being in a Phase 3 set "
                          "is different: those tasks carry arm comparisons already."),
        "cost": ("`out_of_design` has 219 tasks, 50% of those with reference data still having "
                 "room, against 37% of the stricter stratum. The stricter strata remain reported, "
                 "so a reader who rejects this argument can read the conservative number."),
    },
    {
        "n": 2, "on": "2026-11-12",
        "made_before": "any X22 run existed; the frozen look boundaries are carried over unchanged",
        "change": ("stage 3's PRIMARY deliverables become the bounded effect estimate and the "
                   "no-harm claim; the exact-McNemar significance test is demoted to a declared "
                   "secondary, stated as underpowered below f = 0.20. No set, test, stratum, look "
                   "schedule or alpha changes."),
        "why": ("gates/power_check.py, run before any X22 run: the design is at its ceiling (2, 3 "
                "and 5 runs per task give power 0.19/0.20/0.19 at f=0.10, so more runs do not "
                "help, and a 33-task mechanism subgroup is worse), it detects the effect only for "
                "f >= 0.30, and if the card works only through the mechanism it names then f on "
                "this stratum cannot exceed 0.17 -- 27 of the 159 tasks with room are "
                "settings-like. The significance test is therefore more likely than not to be "
                "inconclusive, structurally."),
        "justification": ("declaring this before the runs is the difference between a bounded "
                          "result and a failed one. Three deliverables are certain regardless of "
                          "the test: the first complete population pass rate for Astra on the "
                          "corrected guest; a no-harm claim on 219 tasks never used to design the "
                          "card, well powered because it is a monotone count; and an interval that "
                          "turns the in-sample '+20 points on class F' into 'at most +X on tasks "
                          "never used to design it'. An inconclusive test then has a reading of "
                          "its own: the card's effect does not extend materially beyond the task "
                          "family it was written for."),
        "cost": ("the campaign can no longer claim a confirmed population-level effect unless the "
                 "card works well beyond its named mechanism, which is exactly what the screen "
                 "measures."),
    },
    {
        "n": 3, "on": "2026-11-12",
        "made_before": "any X22 run existed; no set, arm, test, stratum or alpha changes",
        "change": ("the observation surface is declared PER ARM instead of once for the campaign. "
                   "`a0`, `e1card2` and `e1b2` observe `screenshot`; `code2` observes "
                   "`screenshot+command_output`. Every run records its own surface in provenance "
                   "and Gate B expects the one its arm has."),
        "why": ("the harness recorded `observation: screenshot` on every run, including the code "
                "arms, and that is false: `run_command` returns the exit code, stdout and stderr "
                "of the command to the model, capped at 8000 characters each. The statement is a "
                "protocol claim about what the model can see, so an arm that hands it text read "
                "from the guest was being described as if it saw only pixels."),
        "justification": ("the alternative -- suppressing command output -- would make "
                          "`run_command` useless and would change the arm X12 already measured. "
                          "The honest fix is to declare the difference: GUI perception stays "
                          "screenshot-only in every arm, command output is admitted in the code "
                          "arms under the tool contract, and the record says so."),
        "cost": ("`code2` is no longer comparable to the other three stage-1 arms on perception: "
                 "a stage-1 table ranking the four arms must carry the caveat that one of them "
                 "reads text the others cannot see, so a difference in its favour is not "
                 "attributable to the prompt alone."),
    },
    {
        "n": 5, "on": "2026-11-15",
        "made_before": "any run of pkgfix3d existed",
        "change": ("every run records a second, independent axis next to the official score: "
                   "`result.json.infra_validity`, from one read-only probe of the guest taken "
                   "after the agent stops and before scoring. Its `evidence_class` is derived by "
                   "data/inconclusive_rule.py (sha256 " + inconclusive_rule.rule_hash()
                   + ") from the probe ALONE. INCONCLUSIVE_ENVIRONMENT and UNKNOWN "
                   "are excluded from pass rates and reported as their own classes."),
        "why": ("INC-2026-11-15-01: a reward of 0.00 produced by getters that read nothing, on a "
                "guest that was already gone, is not evidence about the agent. Three of the "
                "renounced 69 runs were recorded that way."),
        "justification": ("the two axes are never merged. The official checker's verdict, reward "
                          "and source stay byte for byte as produced -- the class is a second "
                          "field, never an override, and the verdict is deliberately not an input "
                          "to the classification, or the class would depend on the outcome. The "
                          "rule was frozen in its own commit (298c594) before anything applied "
                          "it, because it decides the denominator of every pass rate."),
        "cost": ("empty artefact capture is recorded but is NOT a criterion: an agent that never "
                 "created the file also leaves files_captured 0, so keying on it would discard "
                 "genuine agent failures. The B7 ambiguity therefore stays open and is declared. "
                 "No guest recovery, no checker re-run, no retroactive relabelling: runs produced "
                 "before this amendment keep their records and get UNKNOWN. An "
                 "INCONCLUSIVE_ENVIRONMENT attempt may be repeated at most once, as a fresh run "
                 "with a fresh sandbox, with the inconclusive artefacts preserved."),
    },
    {
        "n": 4, "on": "2026-11-15",
        "made_before": "any run of pkgfix3d existed",
        "change": ("the campaign restarts under the tree suffix `pkgfix3d` and a new tag, "
                   "`phase3-confirmatory-d-frozen`. The 69 runs of the first attempt (suffix "
                   "`pkgfix3c`, tag `phase3-confirmatory-frozen`, commit 8de94cf) are RENOUNCED: "
                   "kept on disk as development data, never pooled into any pkgfix3d analysis, "
                   "never reused in the primary."),
        "why": ("INC-2026-11-15-01. A Daytona sandbox that degrades AFTER the setup verification "
                "leaves no mark the harness records: the agent reports it cannot reach the "
                "application and answers [INFEASIBLE], the evaluator's getters then read nothing "
                "(files_captured 0, no final screenshot, the B7 ambiguity), and the official "
                "checker returns reward 0.00 with setup_error None. 3 of 69 runs were recorded as "
                "agent FAILUREs on that path. A reward of 0.00 produced by getters that read "
                "nothing is not evidence about the agent."),
        "justification": ("restarting costs 2.25M fresh input tokens, about 10% of one weekly "
                          "window, against 1.61-1.85 windows for the whole stage and 2.83 "
                          "available before the 29/11 no-run date. The alternative -- continuing "
                          "and excluding the affected runs in analysis -- would decide the "
                          "denominator of the primary result after seeing which runs it removes."),
        "cost": ("the 69 runs (63 a0, 6 e1card2, 4.8% of stage 3) are not reused. The defect "
                 "itself is NOT fixed by this amendment: the minimal patch in this commit closes "
                 "a verified fail-open liveness probe (_process_running read the proxy's error "
                 "body as pgrep output) which is a real defect but demonstrably NOT the mechanism "
                 "of those 3 runs. A guest-reachability check at scoring time (P2) would address "
                 "it and is deliberately NOT included: it changes what counts as an agent "
                 "verdict, so it is a method decision to pre-register on its own, not a bug fix. "
                 "Until it is taken, runs of this class stay ambiguous and must be identified in "
                 "analysis with results/_incidents/INC-2026-11-15-01/scan.py."),
    },
]

# The four stages the user confirmed on 2026-11-12. Astra only: Sonnet runs on a separate quota and
# is not part of X22's claims (it may mirror stage 3 later, in its own trees, declared separately).
STAGES = (
    {"stage": 1, "set": "heldoutP", "arms": ["a0", "e1card2", "e1b2", "code2"],
     "role": "pre-registered confirmation of X16 and X20, fresh and interleaved; isolates card, "
             "evaluator paragraph and tool against the same baseline"},
    {"stage": 2, "set": "heldoutCsat", "arms": ["a0", "e1card2"],
     "role": "no-harm screen on never-cited tasks the reference model always passed"},
    {"stage": 3, "set": "population361", "arms": ["a0", "e1card2"],
     "role": "PRIMARY SCIENTIFIC RESULT: population screen, paired by task"},
    {"stage": 4, "set": "heldoutC", "arms": ["a0", "e1card2"],
     "role": "recorded and declared underpowered (6 tasks: the held-out pool is exhausted, E6)"},
)

# Stage 3's analysis, fixed now. Two asymmetric binary definitions, because the two questions are:
# a gain is a task the arm rescues (lenient), harm is a task the arm breaks (strict). With 2 runs
# per task neither definition is a majority, so both are stated rather than one being implied.
STAGE3_DESIGN = {
    "unit": "task",
    "runs_per_task": 2,
    "solved_for_gain": ">=1 of 2 runs pass",
    "solved_for_harm": "2 of 2 runs pass",
    # amendment 2: the primary deliverables are the bounded estimate and the no-harm
    # claim; the significance test is a declared secondary, underpowered below f = 0.20
    # (gates/power_check.py, run before any X22 run existed).
    "primary_deliverables": [
        "bounded effect estimate: mean paired per-task difference with a task-clustered "
        "bootstrap 95% interval, reported as an upper bound on the card's population effect",
        "no-harm at population scale: the count of tasks the baseline solves and the arm breaks "
        "under the strict definition; a monotone count, well powered at this n",
        "the first complete population pass rate for Astra on the corrected guest (A0 alone)",
    ],
    "secondary_test": ("one-sided exact McNemar on discordant tasks (b ~ Binomial(b+c, 0.5) "
                       "under H0), DECLARED UNDERPOWERED below f = 0.20: power 0.19 at f=0.10, "
                       "0.55 at 0.20, 0.88 at 0.30"),
    "inconclusive_reading": ("an inconclusive test is reported as a finding, not a gap: the "
                             "card's effect does not extend materially beyond the task family "
                             "it was written for"),
    # amendment 1: see AMENDMENTS. `out_of_design` is the population minus the tasks of a Phase 3
    # set; the stricter strata below stay as pre-registered sensitivities.
    "primary_stratum": "out_of_design",
    "sensitivity_strata": ["primary_out_of_sample", "never_cited", "all361"],
    "looks_at_task_fractions": [1 / 3, 2 / 3, 1.0],
    "look_rule": ("a task enters a look only when all its runs are complete on BOTH arms; between "
                  "two looks the data are not examined, and the look register is append-only"),
    "futility": ("at each look, assume every task still to complete turns discordant in the arm's "
                 "favour; if the exact McNemar p with (b + n_remaining, c) still does not cross the "
                 "final boundary, the arm cannot win and the stage stops. Arithmetic, not "
                 "probabilistic"),
    "harm_rule": ("stop and report harm if, under solved_for_harm, c - b crosses the mirror "
                  "boundary, or the mean paired difference is <= -10 points with the interval "
                  "entirely below 0"),
    "confirmation_of_harm": ("any task that flips negative under solved_for_harm is re-run at 5 "
                             "runs before being called harm: at 2 runs a flip can be noise"),
    "boundaries": None,   # filled by gates/calibrate.py, frozen before the first look
}


def cited(docs):
    out = set()
    for rel in docs:
        path = ROOT / rel
        if not path.exists():
            raise SystemExit(f"{rel} is missing: the strata would be computed on a short list")
        out |= set(_ID8.findall(path.read_text(errors="replace")))
    return out


def population():
    ids = [l.strip() for l in POPULATION.read_text().splitlines()
           if l.strip() and not l.lstrip().startswith("#")]
    lock = json.loads((HERE / "astra_official361_lock.json").read_text())["population"]
    digest = hashlib.sha256(("\n".join(ids) + "\n").encode()).hexdigest()
    if digest != lock["sha256"] or len(ids) != lock["count"]:
        raise SystemExit("population file does not match the frozen campaign lock")
    return ids, digest


def strata():
    ids, digest = population()
    sets = json.loads((config.DATA_DIR / "phase3_sets.json").read_text())["sets"]
    in_set = {t for name, s in sets.items() if name != "population361" for t in s["tasks"]}
    arm_cited, log_cited = cited(ARM_DOCS), cited(LOG_DOCS)
    out_of_design = [t for t in ids if t not in in_set]
    primary = [t for t in out_of_design if t[:8] not in arm_cited]
    never = [t for t in primary if t[:8] not in log_cited]
    return {"population_sha256": digest, "all361": ids, "out_of_design": out_of_design,
            "primary_out_of_sample": primary, "never_cited": never}


def build():
    # phase3 reads the campaign from the environment at import time, and group() refuses a set
    # that belongs to the other campaign -- so the lock must be generated inside its own campaign.
    if phase3.SUFFIX != SUFFIX:
        raise SystemExit(f"run with OSW_PHASE3_SUFFIX={SUFFIX} (phase3 is on {phase3.SUFFIX!r})")
    s = strata()
    sets = phase3.load_sets()
    groups = []
    for stage in STAGES:
        for arm in stage["arms"]:
            g = phase3.group("astra", arm, stage["set"], sets)
            groups.append({"stage": stage["stage"], "model": "astra", "arm": arm,
                           "set": stage["set"], "tree": g["tree"],
                           "tasks": len(g["tasks"]), "runs_per_task": g["runs"],
                           "runs": len(g["tasks"]) * g["runs"]})
    return {
        "campaign": "x22",
        "about": ("Confirmatory campaign of Phase 3, allocation confirmed by the user on "
                  "2026-11-12. Gate A refuses any group this lock does not declare."),
        "fixed_on": "2026-11-12",
        "harness_tag": TAG,
        "tree_suffix": SUFFIX,
        "model": config.ASTRA_MODEL,
        "reasoning_effort": config.ASTRA_REASONING_EFFORT,
        "codex_cli_version": config.ASTRA_CODEX_VERSION,
        "image": config.SUFFIX_IMAGES[SUFFIX],
        "evaluator_commit": EVALUATOR_COMMIT,
        "max_steps": config.MAX_STEPS,
        "screen_size": f"{config.SCREEN_WIDTH}x{config.SCREEN_HEIGHT}",
        "arm_addendum_sha256": {a: arms.provenance(a)["arm_addendum_sha256"]
                                for a in ("e1card2", "e1b2", "code2")},
        "arm_tools": {a: list(arms.tools(a)) for a in ("e1card2", "e1b2", "code2")},
        # Adopted from proposta_harness_osworld.md section 5 (12/11): "screenshot-only" is false for
        # an arm that adds a command tool, because stdout and stderr reach the model. Declared per
        # arm so no table compares arms as if their observation surface were the same; `code2` must
        # carry this caveat in every row it appears in.
        # ("a0" is this campaign's label for the official protocol, which `arms` names "".)
        "observation_surface": {a: observation_surface("" if a == "a0" else a)
                                for a in ("a0", "e1card2", "e1b2", "code2")},
        "observation_surface_detail": dict(OBSERVATION_SURFACES),
        # proposta_harness_osworld.md section 2.4, adopted 12/11. Stated here because a reader is
        # entitled to know that "the agent acts only through `computer`" is a verified claim about
        # what happened, not a property the harness can guarantee in advance.
        "tool_surface_enforcement": {
            "mode": "configured in advance, verified after execution, never prevented in flight",
            "configured": ("the MCP server registers `computer` plus the arm's declared tools and "
                           "nothing else; Codex runs with its own tools disabled and an explicit "
                           "allowed-MCP-tools list, Claude Code with every non-MCP tool denied"),
            "verified": ("every run's transcript and, for Codex, its rollout are audited for a "
                         "call to anything else (agent_non_computer_tool_calls); an unverifiable "
                         "run is never recorded as clean"),
            "on_violation": ("the run is scored FAILURE with reward 0 and labelled "
                             "`tool_surface_violation`, never retried and never excluded -- "
                             "either would resample toward runs that happen not to violate"),
            "limit": ("the audit runs when the agent has stopped. A call that slipped past the "
                      "configuration has already executed in the guest by the time it is seen, so "
                      "the guarantee is detection, not prevention. The `code` arm sat at 7.1%, "
                      "which is why Gate B halts the campaign above 5% of a 40-run window."),
        },
        # sorted, so the order of the list in this file can never make the record look like a
        # different chronology than the amendment numbers state
        "amendments": sorted(AMENDMENTS, key=lambda a: a["n"]),
        "stages": list(STAGES),
        "groups": groups,
        "total_runs": sum(g["runs"] for g in groups),
        "stage3": {**STAGE3_DESIGN,
                   "strata_sizes": {k: len(v) for k, v in s.items() if isinstance(v, list)},
                   "population_sha256": s["population_sha256"],
                   "strata": {k: v for k, v in s.items() if isinstance(v, list)}},
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--amend", action="store_true",
                    help="rewrite an existing lock; refused once a boundary or a run exists")
    a = ap.parse_args(argv)
    lock = build()
    print(f"campaign {lock['campaign']}, tag {lock['harness_tag']}, suffix {lock['tree_suffix']}")
    for g in lock["groups"]:
        print(f"  stage {g['stage']}  {g['arm']:8} {g['set']:14} "
              f"{g['tasks']:3} x {g['runs_per_task']} = {g['runs']:4} runs")
    print(f"  TOTAL {lock['total_runs']} runs")
    print(f"  stage-3 strata: {lock['stage3']['strata_sizes']}")
    if not a.write:
        print("\n(dry run: pass --write)")
        return
    if LOCK.exists():
        # A lock may be amended only while nothing depends on it yet: no frozen look boundary
        # (so no look can have been taken) and no results tree of this campaign on disk.
        current = json.loads(LOCK.read_text())
        existing = sorted((config.RESULTS_DIR).glob(f"*_{SUFFIX}*_official"))
        if existing:
            raise SystemExit(f"{LOCK.name}: results already exist for this campaign "
                             f"({len(existing)} trees); the lock is never regenerated")
        if not a.amend:
            raise SystemExit(f"{LOCK.name} exists; pass --amend to rewrite it (allowed only "
                             "while no run of the campaign exists)")
        # Frozen boundaries are evidence, not a draft: carry them over instead of recomputing, so
        # an amendment can never silently re-roll the look schedule or the alphas.
        frozen = (current.get("stage3") or {}).get("boundaries")
        if frozen is not None:
            lock["stage3"]["boundaries"] = frozen
            print("carried over the frozen look boundaries unchanged")
    LOCK.write_text(json.dumps(lock, indent=2) + "\n")
    print(f"\nwritten {LOCK}")


if __name__ == "__main__":
    main()
