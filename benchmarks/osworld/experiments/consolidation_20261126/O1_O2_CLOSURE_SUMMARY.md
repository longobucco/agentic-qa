# Closure Summary: O1 (`e1card2`) and O2 (`A0-clean-H1`)

**Date**: 2026-12-01  
**Schedule**: Last run `2026-12-10 23:59 CET`; final analyses `2026-12-11`; freeze `2026-12-12`.

## O1 — Environment Capability Card (`e1card2`): CLOSED (`INCONCLUSIVE`)
- **Pre-registered Phase 1 (`34/34` valid pairs, `f3b7ef2`)**:
  - Primary `os` independent (`n = 20`): `13/20` vs `12/20` (`b=2, c=1`, `+5.0 pp`, `95% CI [-11.83, +21.83 pp]`, exact McNemar `p = 1.0000` -> `INCONCLUSIVE`).
  - Fresh `os` (`n = 14`): `9/14` vs `9/14` (`0/0`).
  - Secondary VLC (`n = 8`): `3/8` vs `3/8` (`0/0`); Negative control `active-tab` (`n = 5`): `2/5` vs `2/5` (`0/0`).
  - **Paired bootstrap contrast** (`10,000` task-level resamples, `seed = 20261201`) across all `34` `mechanism_applicable` pairs: mean `+2.94 pp`, `95%` bootstrap CI `[-5.88, +11.76 pp]` (on `n = 20` primary `os` independent: `+5.00 pp`, `95%` bootstrap CI `[-10.00, +20.00 pp]`).
  - **Mechanistic attribution & downward ceiling correction**: The `+1` net in `os` came from an `A0` tool-surface violation (`48d05431`) and an infeasible refusal (`4783cc41`), **not** from `gsettings`/`dconf`. Primary Bayesian posterior (`w1 = 0.0`, skeptical prior): `OR = 1.105 [0.449, 2.718]`, $P(\mu_\theta > 0) = 0.5698$.
- **Disposition**: Closed; no `no_harm` or `E1` runs for `e1card2`.

## O2 — Protocol Hygiene (`A0-clean-H1`): PRIMARY CONFIRMED + BLOCK A NO-HARM PASSED
- **Targeted violation test (`19` non-E1 tasks × `2` reps = `38/38` valid pairs, `f091b3f`)**:
  - Primary violation rate: **`13/38` (`34.21%`) -> `0/38` (`0.00%`)**, `-100.0%` relative reduction, exact sign-flip **`p = 0.0039`** (`SIGNIFICANT`).
  - Secondary pass rate: **`12/38` (`31.58%`) -> `20/38` (`52.63%`)**, `+21.05 pp` (task-clustered 95% CI `[+2.53, +39.57 pp]`, exact sign-flip `p = 0.0625`), $\Delta_{\text{FD}} = 0$.
- **No-harm Block A (`46/48` valid pairs, `c25cd28`)**:
  - Pass rate: `38/46` (`82.61%`) -> `39/46` (`84.78%`), **`1` recovery / `0` regressions** (`+2.17 pp`, `95% CI [-2.04, +6.39 pp]`, `p = 1.0000`); no-relaunch sensitivity (`n = 42`): `1` recovery / `0` regressions; `0/46` violations; `-9.76%` API-eq cost delta.
- **Next steps (frozen offline, awaiting approval)**: Block B (`60` remaining fresh tasks, `h1_noharm_blockB_60/`) and E1 confirmation (`55` tasks, `h1_e1_confirmation_55/`).
