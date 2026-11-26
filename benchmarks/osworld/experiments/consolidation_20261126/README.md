# Offline Consolidation and Lever Selection Package (2026-11-26)

This tracked directory contains the offline synthesis, 361-task exposure registry, consolidated failure model, lever evaluation, primary literature verification, stratified power analysis (including intra-task correlation $\rho$), and pre-registered experimental plan for `gpt-6-astra` (`reasoning_effort=max`, `codex-cli 0.153.4`) on OSWorld-Verified (`pkgfix3`).

All analyses were conducted strictly offline with zero LLM calls, zero sandbox executions, zero edits to frozen baselines or candidates, and zero trajectory inspection of the 55 E1 confirmation tasks.

## Contents

- `EXPOSURE_AND_FAILURE_MODEL.md` — 361-task exposure registry with static-property verification of `mechanism_applicable` (zero dependence on `A0` outcomes), separate reporting of the `20` fresh/unexposed and `14` evaluation-used tasks (including per-task experiment/arm audit flagging the `4` prior `e1card2`/`e1b2`-exposed tasks), `partially_exposed_E1` marking, and consolidated failure taxonomy over the `521` frozen baseline failures.
- `LEVERS_AND_LITERATURE.md` — Assessment of the candidate levers (`e1card2` with `50` vs. `55` denominator reconciliation, `A0-clean-H1`, premature-`DONE` content errors) and primary-source literature verification.
- `SHORTLIST_AND_EXPERIMENTAL_PLAN.md` — Unified pre-registered `mechanism_applicable` test (`2–3` unanalyzed smoke runs -> all `34` non-E1, non-design tasks, balanced order, mid-run checkpoint), `no_harm` (`n=20`) and `E1` (`n=55`) phases, exact McNemar power (`n=34`, `n=30`, `n=20`, `n=5`, `n=55`) plus $\rho$-adjusted $R=2$ power, lower-priority `A0-clean-H1` scoped to the `23` historical violation tasks, and historical cost intervals from `640` non-E1 `pkgfix3` runs.
- `exposure_registry_361.csv` — Task-level registry for all `361` OSWorld-Verified UUIDs (including `historical_tool_violation` flag).
- `exposure_summary.json` — Machine-generated aggregate counts, `14`-task arm audit, `23`-task violation list, stratum power tables (exact $R=1$ and $\rho$-adjusted $R=2$), and non-E1 cost distributions.

## Reproduction

```bash
.venv/bin/python benchmarks/osworld/experiments/arl_audit/build_consolidation_tables.py
```

## Related Closed Audit

- ARL v1 offline causal audit (`NO-GO`, trigger not supported by the data): `benchmarks/osworld/experiments/arl_audit/ARL_OFFLINE_AUDIT_REPORT.md` (branch `exp/arl-offline-audit`, commit `a811855`).
