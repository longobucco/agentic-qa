# Offline Consolidation and Lever Selection Package (2026-11-26)

This tracked directory contains the offline synthesis, 361-task exposure registry, consolidated failure model, lever evaluation, primary literature verification, stratified power analysis (including intra-task correlation $\rho$), and pre-registered experimental plan for `gpt-6-astra` (`reasoning_effort=max`, `codex-cli 0.153.4`) on OSWorld-Verified (`pkgfix3`).

All analyses were conducted strictly offline with zero LLM calls, zero sandbox executions, zero edits to frozen baselines or candidates, and zero trajectory inspection of the 55 E1 confirmation tasks.

> **Pre-registered expectation & authorized scope**: For the authorized Phase 0 (`2–3` unanalyzed smoke runs) and Phase 1 (`34` `mechanism_applicable` tasks on `gpt1` weekly quota, primary analysis = `21` `os` tasks, secondary = `8` VLC `base_setup`, negative control = `5` `active-tab`), **the most likely frequentist outcome is `INCONCLUSIVE` (`p >= 0.05`)**, which will never be reported as negative; in that case, the report delivers exact paired counts/CIs, hierarchical Bayesian posteriors under a skeptical prior (`X10` + Phase 1), process measures (`gsettings`/`dconf`, probe before `[INFEASIBLE]`), `gpt1` weekly quota consumption, and calibrated false-`DONE` excess. See `benchmarks/osworld/experiments/e1card2_mech_test/PROTOCOL_PHASE0_PHASE1.md`. `E1`, `A0-clean-H1`, and `no_harm` remain unauthorized until new approval.

## Contents

- `EXPOSURE_AND_FAILURE_MODEL.md` — 361-task exposure registry with static-property verification of `mechanism_applicable` (zero dependence on `A0` outcomes), literal `E1C2_CARD` clause mapping for each sub-bucket (`os`, `base_setup` VLC, `active-tab`), separate reporting of the `20` fresh/unexposed and `14` evaluation-used tasks (flagging the `4` prior `e1card2`/`e1b2`-exposed tasks), `partially_exposed_E1` marking, and consolidated failure taxonomy over the `521` frozen baseline failures.
- `LEVERS_AND_LITERATURE.md` — Assessment of the candidate levers (`e1card2` with `50` vs. `55` denominator reconciliation, `A0-clean-H1`, premature-`DONE` content errors) and primary-source literature verification.
- `SHORTLIST_AND_EXPERIMENTAL_PLAN.md` — Unified pre-registered `mechanism_applicable` test (`2–3` unanalyzed smoke runs -> all `34` non-E1, non-design tasks, balanced order, mid-run checkpoint), `no_harm` (`n=20`) and `E1` (`n=55`) phases, exact McNemar power (`+8/+10/+13/+22/+33 pp`, with `p >= 0.05` pre-registered as `INCONCLUSIVE`), empirical baseline ICC $\hat{\rho}$-adjusted $R=2$ power, historically calibrated false-`DONE` stopping rule, lower-priority `A0-clean-H1` scoped to the `23` historical violation tasks, and historical cost intervals from `640` non-E1 `pkgfix3` runs.
- `exposure_registry_361.csv` — Task-level registry for all `361` OSWorld-Verified UUIDs (including `historical_tool_violation` flag).
- `exposure_summary.json` — Machine-generated aggregate counts, `14`-task arm audit, `23`-task violation list, stratum power tables (exact $R=1$ and $\rho$-adjusted $R=2$), and non-E1 cost distributions.

## Reproduction

```bash
.venv/bin/python benchmarks/osworld/experiments/arl_audit/build_consolidation_tables.py
```

## Related Closed Audit

- ARL v1 offline causal audit (`NO-GO`, trigger not supported by the data): `benchmarks/osworld/experiments/arl_audit/ARL_OFFLINE_AUDIT_REPORT.md` (branch `exp/arl-offline-audit`, commit `a811855`).
