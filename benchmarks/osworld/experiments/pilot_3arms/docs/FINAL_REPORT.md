# Final Experimental Closure Report: A0-pkgfix3, Spec-Anchor, and RO-ACI on OSWorld-Verified

All numerical figures in this report are generated reproducibly by `benchmarks/osworld/experiments/pilot_3arms/generate_closure_tables.py` and stored in `benchmarks/osworld/experiments/pilot_3arms/docs/summary_metrics.json`. Raw trajectories and the 55 E1 confirmation tasks were not executed or modified.

## 1. Definitions

- **Task**: A unique OSWorld-Verified problem instance identified by UUID (`N = 361` total benchmark tasks).
- **Slot**: A planned `(task, repetition)` evaluation cell in the historical `pkgfix2` baseline (`361 x 5 = 1,805` planned slots).
- **Attempt**: A single executed episode of one arm on one task in a fresh Daytona sandbox.
- **Valid episode**: An attempt meeting the frozen validity rule (`infra_validity.evidence_class == "AGENT_EVIDENCE"` with official `SUCCESS`/`FAILURE`, plus in focused screening official `FAILURE` due to `tool surface violation` with `agent_returncode == 0` as defined in `focused_validity.py`).
- **Valid pair**: A `(task, repetition)` pair in which both the control arm (`A0-pkgfix3`) and the candidate arm produced valid episodes.
- **Recovery**: A valid pair where `A0-pkgfix3` evaluates to `FAILURE` and the candidate evaluates to `SUCCESS`.
- **Regression**: A valid pair where `A0-pkgfix3` evaluates to `SUCCESS` and the candidate evaluates to `FAILURE`.

## 2. Reconciled Summary Across Phases

Results from distinct samples and designs are reported separately and never pooled into a single benchmark-wide estimate.

| Phase | Sample / Population | Attempts (Valid) | Valid Pairs | Recoveries | Regressions | Both Pass / Both Fail | Recorded API-eq Cost (USD) | Decision |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Smoke | 1 Writer task x 3 arms | 3 (3) | N/A | N/A | N/A | N/A | 2.34 | Technical OK |
| Pilot (3 arms) | 8 targeted tasks (6 target + 2 sentinels) x 2 reps | 48 (47) | 11/12 target | Spec: 3; RO: 3 | Spec: 0; RO: 2 | Spec: 2/6; RO: 0/6 | 87.90 | Spec: EXTEND_TO_SCREENING; RO: STOP |
| General Screening | 30 SRS tasks from 297 eligible (28 executed, 2 unlaunched) | 56 (46) | 21/30 | 0 | 0 | 17 / 4 | 43.58 | INCONCLUSIVO (coverage < 24/30) |
| Focused Screening | 24 margin tasks (14 mixed + 10 persistent_fail) from 79 margin tasks | 48 (48) | 24/24 | 4 (of 11 opp.) | 5 (of 13 opp.) | 8 / 7 | 39.80 | STOP |

Source files:
- Pilot: `archive/tranche1_live_manifest.jsonl`, `archive/tranche2_live_manifest.jsonl` (aggregated by `aggregate_pilot_48.py` and `generate_closure_tables.py`).
- General screening: `screening_block1_manifest.jsonl`, `screening_block2_manifest.jsonl`.
- Focused screening: `focused_screening_manifest.jsonl`, `focused_screening_sample.json`.

## 3. Population Reconciliation (361 -> 297 -> 269 -> 79 -> 24)

1. Starting from the 361 OSWorld-Verified tasks (`TARGET_CAMPAGNA.json`), 64 tasks were excluded with zero overlap: 55 E1 confirmation tasks (`insieme_conferma.json`), 8 pilot tasks (`protocol_frozen.json`), and 1 smoke task. This yielded **297 eligible tasks** (`eligible_population_297.json`).
2. In general screening (`screening_sample_30.json`, SRS with `seed=20261125`, `pi_i = 30/297`), 28 tasks were executed before `STOP_INSUFFICIENT_COVERAGE` fired at task 28; 2 sampled tasks were never launched.
3. For focused screening (`build_focused_screening.py`), the 28 executed general-screening tasks were excluded and the 2 unlaunched tasks returned to the pool, leaving **269 tasks**.
4. Stratifying those 269 tasks using historical `pkgfix2` valid slots (`docs/campaign_analysis/dossier_neon_20261124/dati/task.csv`, never counting missing slots as `FAILURE`) yielded: 188 `other_passing` (`>= 0.80`), 2 `other_unrated`, **14 `mixed`** (`0.20 < r < 0.80`), and **65 `persistent_fail`** (`<= 0.20`).
5. Restricting to the **79 margin tasks** (`14 mixed + 65 persistent_fail`), a single frozen draw (`seed=20261125`, `focused_screening_sample.json`) selected all 14 `mixed` (`pi = 1.0`, weight `1.0`) and 10 `persistent_fail` (`pi = 10/65 = 0.1538`, weight `6.5`).

## 4. Focused Screening Analysis (24 Valid Pairs)

- **Paired outcome**: 4 recoveries (`2b9493d7`, `3680a5ee`, `510f64c8`, `6f81754e`), 5 regressions (`99146c54`, `36037439`, `82bc8d6a`, `4783cc41`, `3b27600c`), 8 `both_pass`, 7 `both_fail`.
- **Net count**: `-1 / 24` (`-4.17 pp`). Exact two-sided McNemar `p = 1.0000`. Exact Clopper-Pearson 95% CI on recovery share among the 9 discordant pairs (`4/9 = 0.4444`): `[0.1370, 0.7880]`.
- **Discordant pair classification**: Full execution trajectories were **not** read for the 9 discordant pairs. Consequently, all 9 pairs are classified as **undetermined** regarding arm causality vs. intrinsic variability (with mixed-task variability noted strictly as a hypothesis).
  - `82bc8d6a` (`chrome`, `mixed`) is retained as a **Spec-Anchor regression**, annotated with `tool surface violation: exec.clock__curr_time`.
  - `4783cc41` (`os`, `mixed`, infeasible task): `A0-pkgfix3` answered `'FAIL'` (`SUCCESS`, `1.0`), whereas `Spec-Anchor` answered `'DONE'` (`FAILURE`, `0.0`, false `DONE`).
- **Contamination adjudication note**: In general screening Block 1, both arms on `00fa164e` triggered `contaminated: true` (`needles: ["results"]` on guest file `expe-results.xlsx` and UI search `"Main Results"`). Original `result.json` files were left unmodified; `contamination_gate_v1` (`contamination_gate.py`) recorded separate `FALSE_POSITIVE` adjudications.

## 5. Cost Analysis (Focused Screening)

- **Complete-cost pairs (`n = 23`)**: Task `36037439` (`sample_index=9`) had missing `A0-pkgfix3` API cost (`None`) and is excluded from relative cost overhead calculation. Across the 23 complete-cost pairs:
  - `A0-pkgfix3`: `\$15.4254`
  - `Spec-Anchor`: `\$22.4684`
  - Relative overhead: **`+45.66%`** (exceeds the frozen `+35%` `STOP` threshold).
- **Post-hoc sensitivity (`n = 22`, excluding `bb83cab4`)**: A single outlier (`bb83cab4`, `libreoffice_impress`, `A0 = \$0.88` / 19 steps vs. `Spec-Anchor = \$6.52` / 85 steps, `+\$5.64`) accounts for most of the cost delta. Declared strictly as a post-hoc sensitivity excluding `bb83cab4`: `A0 = \$14.5411`, `Spec-Anchor = \$15.9451`, overhead **`+9.66%`**.
- **Daytona estimated spend**: `\$1.2294` across all 48 focused-screening attempts (separate from API-equivalent cost; all 48 sandboxes verified `ABSENT_DELETED`).

## 6. Pilot vs. Screening Discrepancy (Hypothesis)

In the targeted pilot (selected specifically for O5 minimality and O7 verification failures where `A0-pkgfix3` scored `2/11`), `Spec-Anchor` achieved `5/11` (`+3` net, `0` regressions). On broader samples not selected for O5/O7 (general screening `0/21` net; focused screening `-1/24` net), no net gain was observed. Plausible hypotheses (not directly separable without trajectory-level causal analysis) include: task-class specificity of O5/O7 errors, regression to the mean after targeted task selection, and single-repetition variance on mixed tasks.

## 7. Limitations and Three-Level Conclusions

### Limitations
- Single repetition per task in both screening phases.
- Small per-application counts in each screening sample.
- Reference populations (`297` eligible; `79` margin subpopulation) do not yield a direct estimate for the full 361-task benchmark.
- The 55 E1 confirmation tasks were never executed and remain excluded.

### Conclusions
1. **Supported**: `Spec-Anchor` produced a favorable paired signal on the targeted O5/O7 pilot micro-set (`5/11` vs. `2/11`, `0` regressions), but failed the frozen screening criteria on the 24-task margin sample (`-1/24` net, `5` regressions, `+45.66%` overhead on 23 complete-cost pairs), resulting in a formal **`STOP`** decision. `RO-ACI` failed pilot criteria (`+1/11` net, `2/2` regressions on `A0=SUCCESS`) and was stopped.
2. **Not demonstrated**: Any general net improvement of `Spec-Anchor` or `RO-ACI` over `A0-pkgfix3` on OSWorld-Verified.
3. **Undetermined**: Causal attribution of the 9 discordant focused-screening pairs (trajectories not read), performance on the 55 unexecuted E1 tasks, and the broader potential of alternative read-only interfaces outside this `RO-ACI` prototype.
