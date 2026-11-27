# Experimental Chapter Outline (Thesis Draft Structure)

**Target schedule**: Experimental results frozen by **2026-12-11**; writing-only window **2026-12-15 to 2026-12-18**.

## 1. Experimental Setup, Reproducibility, and Validity Infrastructure
- **1.1 Benchmark & Frozen Baseline**: OSWorld-Verified (`361` tasks, pinned `xlang-ai/OSWorld@091f5ef`), `gpt-6-astra` (`reasoning_effort=max`, `codex-cli 0.153.4`), frozen `pkgfix2` baseline (`1,788/1,805` valid slots, `70.86%` pass rate, `521` failures).
- **1.2 Environment Fidelity Correction (`pkgfix3`)**: Thin-layer fixes (`G1` XDG, `G2` LibreOffice save, `G3` — `25/35` vs `0/35`), pinned Daytona digest `5d319f5fe...`, non-pooling rule against `pkgfix2`.
- **1.3 Exposure Registry & Holdout Governance**: 361-task registry (`exposure_registry_361.csv`), strict separation of `used_for_design` (`50`), `used_for_evaluation` (`139`), `baseline_only` (`115`), `unexposed` (`2`), and `partially_exposed_E1` (`55`, zero trajectory access).
- **1.4 Measurement Validity & Quota Governance**: `inconclusive_rule.py`, contamination gate, `tool_surface_violation` official failure rule, `gpt1` (`prolite`) read-only quota register (`20%` residual reserve, `week_used=None` never treated as unlimited), post-run Daytona sandbox deletion verification.

## 2. Failure Taxonomy and Empirical Power Analysis
- **2.1 Consolidated Failure Model (`521` Baseline Failures)**: Exact mechanical counts (`44` tool-surface violation slots on `23` tasks; `30` `gsettings`/`dconf` slots; `40` `G1` slots) vs. stratified audit (`n = 83`: evaluator `20.9%`, ambiguity `13.1%`, live web `13.8%`, `O5`/`O7` content errors `15.8%`).
- **2.2 Empirical Intra-Task Correlation ($\hat{\rho}$) & Power Limits**: One-way ANOVA ICC(1) on `pkgfix2` (`5` reps/task): $\hat{\rho} = 0.8189$ overall (`0.8158` non-E1, `0.8662` `mechanism_applicable`, `0.8002` `no_harm`). Design-effect analysis ($\text{DEFF} = 1 + (R-1)\rho$) showing why $R=2$ adds only `+7–10%` effective sample size and why single-repetition coverage across unique tasks dominates.
- **2.3 Per-Stratum Detectability**: Exact two-sided McNemar power across `n = 20–55` for `+4` to `+33 pp`, proving `E1` alone (`n = 5` `mech`) has `0.0000` power for mechanism testing and pre-registering `p >= 0.05` as `INCONCLUSIVE` rather than `NEGATIVE`.

## 3. Initial Lightweight Harness Interventions (Pilot, Screenings, and ARL Offline Audit)
- **3.1 Three-Arm Pilot (`A0-pkgfix3` vs. `Spec-Anchor` vs. `RO-ACI`)**: `47/48` valid runs (`1` `429` invalidation); `RO-ACI` `STOP` (`2/2` regressions); `Spec-Anchor` `5/11` vs `2/11` -> `EXTEND_TO_SCREENING`.
- **3.2 General Screening (`Spec-Anchor`)**: `56/60` runs, `21` valid pairs, `0` recoveries / `0` regressions -> `INCONCLUSIVE` (`< 24/30` coverage; sensitivity note on corrected validity rule).
- **3.3 Focused Screening (`Spec-Anchor`, `24` Margin Tasks)**: `48/48` valid, `4` recoveries / `5` regressions (`net = -1/24`), `+45.66%` complete-cost overhead (post-hoc `+9.66%` without `bb83cab4`) -> **`STOP`**.
- **3.4 Action-Recovery Loop (ARL v1) Offline Causal Audit**: Pre-registered disjoint `24` calibration + `24` verification episodes (`0` E1 overlap); `0/12` verification triggers (`95% CP CI [0.000, 0.265]`) and `0/27` across all non-E1 `FAILURE` episodes -> **`NO-GO`** (*trigger not supported by the data*).

## 4. Pre-Registered Evaluation of the Environment Capability Card (`e1card2`, Phase 1)
- **4.1 Motivation & Static-Property Stratum Definition**: Reconciliation of exploratory `X5`/`X10`/`X12` denominators (`50` vs. `55`), static `mechanism_applicable` definition (`app` + `evaluator_func` only, zero `A0` outcome leakage), and literal `E1C2_CARD` clause mapping (`os` primary `n=21`, `base_setup` VLC secondary `n=8`, `active-tab` negative control `n=5`).
- **4.2 Execution & Operational Compliance**: `34/34` valid pairs (`69` episodes, `1/6` infra relaunch on `efcf0d81`, `0` `429`s, `harness_dirty: 0/69`, `69/69` sandboxes `ABSENT_DELETED`, `+8%` `gpt1` quota, `5.83 h`, `-0.88%` API-eq delta, $\Delta_{\text{FD}} = -1$). *(Phase 0 smoke excluded from efficacy claims.)*
- **4.3 Primary, Secondary, and Negative-Control Outcomes**:
  - Primary `os` independent (`n = 20`): `13/20` vs `12/20` (`b=2, c=1`, `+5.0 pp`, `p = 1.0000` -> **`INCONCLUSIVE`**); fresh `os` (`n = 14`): `9/14` vs `9/14` (`0/0`).
  - **Downward ceiling correction & mechanistic attribution**: The `+1` net in `os` came from an `A0` tool-surface violation (`48d05431`) and an infeasible refusal (`4783cc41`), **not** from `gsettings`/`dconf` recovery; `base_setup` VLC (`0/0`) and negative control `active-tab` (`0/0`) showed zero difference.
- **4.4 Process Measures (M1–M4) & Hierarchical Binomial-Logistic Posteriors**:
  - Process adherence confirmed (`M1` `gsettings`/`dconf`: `0/34 -> 3/34`; `M3` probe before `[INFEASIBLE]`: `1/6 -> 5/8`; `M4` workarounds: `0/3`), but low activation outside `classF`.
  - Primary Bayesian posterior (`w1 = 0.0`, skeptical prior $\mathcal{N}(0, 0.50^2)$): `OR = 1.105 [0.449, 2.718]`, $P(\mu_\theta > 0) = 0.5698$ (sensitivity `w1 = 0.5`: `0.6253`; `w1 = 1.0`: `0.6751`). Decision: do not proceed to `no_harm` or `E1`.

## 5. Protocol-Hygiene Intervention (`A0-clean-H1`, Pre-Registered — Pending Execution)
- **5.1 Motivation**: Exact mechanical signal (`44/521` `pkgfix2` failures on `23` tasks; `4` `A0` + `2` `e1card2` violations persisted in Phase 1).
- **5.2 Pre-Registered Design**: `19` non-E1 violation tasks × `2` reps (`38` crossover `AB`/`BA` pairs, `76` runs); primary endpoint = paired violation rate; secondary endpoint = pass rate.
- **5.3 Results & Synthesis** *(to be populated after authorized execution)*.

## 6. Cross-Experiment Synthesis and Implications for Fixed-Model Harness Design
- Separating model-training gains, multi-agent/tool gains, environment fidelity (`pkgfix3`), protocol hygiene (`A0-clean-H1`), and fixed-model prompt/harness limits on `gpt-6-astra`.
