# Offline Consolidation and Lever Selection Package (2026-11-26)

This tracked directory contains the offline synthesis, 361-task exposure registry, consolidated failure model, lever evaluation, primary literature verification, stratified shortlist, and 3-stage experimental plan for `gpt-6-astra` (`reasoning_effort=max`, `codex-cli 0.153.4`) on OSWorld-Verified (`pkgfix3`).

All analyses were conducted strictly offline with zero LLM calls, zero sandbox executions, zero edits to frozen baselines or candidates, and zero trajectory inspection of the 55 E1 confirmation tasks.

## Contents

- `EXPOSURE_AND_FAILURE_MODEL.md` — 361-task exposure registry (with `mechanism_applicable` vs. `no_harm` strata and `partially_exposed_E1` marking) and consolidated failure taxonomy over the 521 frozen baseline failures.
- `LEVERS_AND_LITERATURE.md` — Assessment of the three candidate levers (`e1card2` with `50` vs. `55` denominator reconciliation, `A0-clean`, premature-`DONE` content errors) and primary-source literature verification.
- `SHORTLIST_AND_EXPERIMENTAL_PLAN.md` — Shortlist (2 levers + 1 reserve), stratified Stage 2 & Stage 3 design, exact per-stratum McNemar power analysis, historical cost intervals from 640 non-E1 `pkgfix3` runs, and explicit decisions requiring user approval.
- `exposure_registry_361.csv` — Task-level registry for all 361 OSWorld-Verified UUIDs.
- `exposure_summary.json` — Machine-generated aggregate counts, stratum power table, and non-E1 cost distributions.

## Reproduction

```bash
.venv/bin/python benchmarks/osworld/experiments/arl_audit/build_consolidation_tables.py
```

## Related Closed Audit

- ARL v1 offline causal audit (`NO-GO`, trigger not supported by the data): `benchmarks/osworld/experiments/arl_audit/ARL_OFFLINE_AUDIT_REPORT.md` (branch `exp/arl-offline-audit`, commit `a811855`).
