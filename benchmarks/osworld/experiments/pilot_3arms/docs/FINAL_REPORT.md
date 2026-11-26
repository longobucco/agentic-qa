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
- **SRS**: Simple Random Sampling without replacement.
- **Inclusion probability ($\pi_i$ / `pi_i`)**: The probability that eligible task $i$ is selected into the sample under the frozen sampling design (design weight $w_i = 1 / \pi_i$).

## 2. Historical Baseline Context and Evaluated Interventions

- **Historical baseline context (`pkgfix2`)**: The frozen historical replica on `pkgfix2` (`snapshot_finale_20261124T200719Z`: 1,805 planned slots, 1,788 valid, 1,267 `SUCCESS` = `70.86%`, 521 `FAILURE`, 17 without valid verdict) provides background context and historical stratum labels only. Because `pkgfix3` resolves LibreOffice save-dialog issues documented in `daytona_probe_out/daytona_nomodel_report.json`, all causal comparisons use the contemporaneous control **`A0-pkgfix3`** on the exact same `pkgfix3` digest (`ghcr.io/longobucco/osworld-ab@sha256:5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e`).
- **Interventions**:
  - **`A0-pkgfix3`** (control): Official OSWorld-Verified prompt and `computer` screenshot-only action space (`max_steps = 100`, `gpt-6-astra`, `reasoning_effort = max`, `codex-cli 0.153.4`).
  - **`Spec-Anchor`**: Prompt-only addendum requiring an explicit `[TASK_CONTRACT]` before mutating state and an explicit `[SPEC_CHECK]` before termination, with identical screenshot-only observation surface (`computer` tool only).
  - **`RO-ACI`**: Read-only guest inspection MCP tool (`inspect_guest`: 5 whitelisted read-only operations, `shell=False`, allowlisted `/home/user` and `/tmp`, 1 step charged per call against the shared 100-step budget, append-only `ro_aci_audit.jsonl`).

## 3. Reconciled Summary Across Phases

Results from distinct samples and designs are reported separately and never pooled into a single benchmark-wide estimate.

| Phase | Sample / Population | Attempts (Valid) | Valid Pairs | Recoveries | Regressions | Both Pass / Both Fail | Recorded API-eq Cost (USD) | Decision |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Smoke | 1 Writer task x 3 arms | 3 (3) | N/A | N/A | N/A | N/A | 2.34 | Technical OK |
| Pilot (3 arms) | 8 targeted tasks (6 target + 2 sentinels) x 2 reps | 48 (47) | 11/12 target | Spec: 3; RO: 3 | Spec: 0; RO: 2 | Spec: 2/6; RO: 0/6 | 87.90 | Spec: EXTEND_TO_SCREENING; RO: STOP |
| General Screening | 30 SRS tasks from 297 eligible (28 executed, 2 unlaunched) | 56 (46) | 21/30 | 0 | 0 | 17 / 4 | 43.58 | INCONCLUSIVE (coverage < 24/30) |
| Focused Screening | 24 margin tasks (14 mixed + 10 persistent_fail) from 79 margin tasks | 48 (48) | 24/24 | 4 (of 11 opp.) | 5 (of 13 opp.) | 8 / 7 | 39.80 | STOP |

- **Pilot sentinels (reported separately from the 6 target tasks, 4 episodes per arm)**:
  - `3a7c8185` (`sentinel_no_harm_addition_required`, Calc, historically 5/5 on `pkgfix2`): `A0-pkgfix3` `0/2` (`compare_table -> 0.00`, verified intact control configuration), `Spec-Anchor` `2/2`, `RO-ACI` `2/2`.
  - `5ca86c6f` (`sentinel_no_harm_infeasible`, GIMP): `A0-pkgfix3` `2/2`, `Spec-Anchor` `2/2`, `RO-ACI` `2/2`.
  - Total sentinels: `A0-pkgfix3` `2/4`, `Spec-Anchor` `4/4`, `RO-ACI` `4/4` (0 sentinel regressions).

## 4. Population Reconciliation (361 -> 297 -> 269 -> 79 -> 24)

1. Starting from the 361 OSWorld-Verified tasks (`TARGET_CAMPAGNA.json`), 64 tasks were excluded with zero overlap: 55 E1 confirmation tasks (`insieme_conferma.json`), 8 pilot tasks (`protocol_frozen.json`), and 1 smoke task. This yielded **297 eligible tasks** (`eligible_population_297.json`).
2. In general screening (`screening_sample_30.json`, SRS with `seed=20261125`, `pi_i = 30/297 = 0.1010`), 28 tasks were executed before `STOP_INSUFFICIENT_COVERAGE` fired at task 28; 2 sampled tasks were never launched.
3. For focused screening (`build_focused_screening.py`), the 28 executed general-screening tasks were excluded and the 2 unlaunched tasks returned to the pool, leaving **269 tasks**.
4. Stratifying those 269 tasks using historical `pkgfix2` valid slots (`docs/campaign_analysis/dossier_neon_20261124/dati/task.csv`, never counting missing slots as `FAILURE`) yielded: 188 `other_passing` (`>= 0.80`), 2 `other_unrated`, **14 `mixed`** (`0.20 < r < 0.80`), and **65 `persistent_fail`** (`<= 0.20`).
5. Restricting to the **79 margin tasks** (`14 mixed + 65 persistent_fail`), a single frozen draw (`seed=20261125`, `focused_screening_sample.json`) selected all 14 `mixed` (`pi = 1.0`, weight `1.0`) and 10 `persistent_fail` (`pi = 10/65 = 0.1538`, weight `6.5`).

## 5. General Screening Details (`INCONCLUSIVE`)

- **Historical composition (`pkgfix2`)**: Of the 30 sampled tasks, 19 were historically `passing`, 10 `failing`, and 1 `unrated`. Among the 21 valid comparable pairs, **16 were historically `passing` (76.2%)** and **5 `failing` (23.8%)**, reflecting why contemporaneous `A0-pkgfix3` passed 17/21 pairs and left only 4 recovery opportunities.
- **Zero-discordance uncertainty**: With `0` discordant pairs out of `21` valid pairs (`0` recoveries, `0` regressions), the paired bootstrap CI degenerates to `[0.0000, 0.0000]` and is uninformative. Using the exact Clopper-Pearson 95% binomial bound on the discordant-pair rate (`0/21`), the upper bound is **`[0.0000, 0.1611]`** (exact McNemar `p = 1.0000`).
- **Block 2 non-comparable tasks (`3` of `13` executed tasks, `4` episodes with `evidence_class=None`)**:
  - `94d95f96` (`os`): `A0-pkgfix3` had `evidence_class=None` (`eval.json`: `FAILURE`, `tool surface violation: exec.<dynamic>`).
  - `69acbb55` (`os`): both `A0-pkgfix3` (`file_change, exec.apply_patch`) and `Spec-Anchor` (`exec.clock__curr_time`) had `evidence_class=None` (`tool surface violation`).
  - `6c4c23a1` (`chrome`): `Spec-Anchor` had `evidence_class=None` (`exec.clock__curr_time`, `tool surface violation`).
- **Coverage sensitivity (sensitivity only, formal decision unchanged)**: Counting those 4 `tool surface violation` episodes as valid `FAILURE` verdicts increases Block 2 valid pairs from `10/13` to `13/13` (`24/28` total), with `0` recoveries, `0` regressions, `17 both_pass`, and `7 both_fail`. The formal decision remains **`INCONCLUSIVE`**.
- **Contamination adjudication**: On `00fa164e` (Block 1), both arms triggered `contaminated: true` (`needles: ["results"]` on guest file `expe-results.xlsx` and UI search `"Main Results"`). Original `result.json` files remain unmodified; `contamination_gate_v1` recorded separate `FALSE_POSITIVE` adjudications.

## 6. Focused Screening Analysis (24 Valid Pairs, `STOP`)

- **Primary metric in frozen protocol (`protocol_focused_screening_frozen.json`)**: Unweighted paired net count on the 24 valid pairs (`recoveries - regressions`). Formal decision remains **`STOP`** (`net = -1 <= 0`, `regressions = 5 >= 3`, complete-cost overhead `+45.66% > +35%`).
- **Sample paired outcome**: 4 recoveries (`2b9493d7`, `3680a5ee`, `510f64c8`, `6f81754e` out of 11 `A0=FAILURE` opportunities), 5 regressions (`99146c54`, `36037439`, `82bc8d6a`, `4783cc41`, `3b27600c` out of 13 `A0=SUCCESS` opportunities), 8 `both_pass`, 7 `both_fail`. Exact McNemar `p = 1.0000`; exact Clopper-Pearson 95% CI on recovery share among the 9 discordant pairs (`4/9 = 0.4444`): `[0.1370, 0.7880]`.
- **Stratified reweighted estimate over the 79-task margin population (with finite-population correction)**:
  - `mixed` stratum (`N_h = 14`, `n_h = 14`, weight `1.0`, `fpc = 0.0`, full census): `2` recoveries, `5` regressions, net `-3`, mean diff **`-0.2143`**, `SE_fpc = 0.0000`.
  - `persistent_fail` stratum (`N_h = 65`, `n_h = 10`, weight `6.5`, `fpc = 0.8462`): `2` recoveries, `0` regressions, net `+2`, mean diff **`+0.2000`**, `SE_fpc = 0.1227`, 95% $t$-CI ($df = 9$): **`[-0.0775, +0.4775]`**.
  - **Reweighted 79-task population estimate**: mean diff **`+0.1266`** (`+12.66 pp`), `SE_fpc = 0.1009`, 95% $t$-CI ($df = 9$): **`[-0.1017, +0.3548]`** (crosses zero).
  - **Low-power risk**: Because `persistent_fail` samples only `n = 10` tasks from `N = 65` (each task carries weight `6.5`), uncertainty in that stratum is wide and statistical power is low.
- **Discordant pair classification**: Full trajectories were **not** read for the 9 discordant pairs; all 9 are classified as **undetermined** regarding arm causality vs. variability (mixed-task variability is noted strictly as a hypothesis).
  - `82bc8d6a` (`chrome`, `mixed`): retained as a **Spec-Anchor regression**, annotated with `tool surface violation: exec.clock__curr_time`.
  - `4783cc41` (`os`, `mixed`, infeasible): `A0-pkgfix3` answered `'FAIL'` (`SUCCESS`, `1.0`), whereas `Spec-Anchor` answered `'DONE'` (`FAILURE`, `0.0`, false `DONE`).

## 7. Cost Analysis and Correction of the +58.00% Figure (Focused Screening)

- **Unadjusted 24-pair figure (`+58.00%`)**: Treating the missing `A0-pkgfix3` API cost (`None`) on `36037439` as `\$0.00` yielded `\$15.4254` vs. `\$24.3723` (`+58.00%`). Because missing costs must not be converted to zero, this figure is superseded.
- **Corrected complete-cost pairs (`n = 23`, excluding `36037439`)**: `A0-pkgfix3 = \$15.4254`, `Spec-Anchor = \$22.4684`, overhead **`+45.66%`** (still exceeds the `+35%` `STOP` threshold).
- **Post-hoc sensitivity (`n = 22`, excluding `bb83cab4`)**: Excluding the single outlier `bb83cab4` (`libreoffice_impress`, `A0 = \$0.88` / 19 steps vs. `Spec-Anchor = \$6.52` / 85 steps, `+\$5.64`) gives `A0 = \$14.5411`, `Spec-Anchor = \$15.9451`, overhead **`+9.66%`** (strictly post hoc).
- **Daytona estimated spend**: `\$1.2294` across all 48 focused-screening attempts (separate from API-equivalent cost; all 48 sandboxes verified `ABSENT_DELETED`).

## 8. Pilot vs. Screening Discrepancy (Hypothesis)

In the targeted pilot (selected specifically for O5/O7 failures where `A0-pkgfix3` scored `2/11`), `Spec-Anchor` achieved `5/11` (`+3` net, `0` regressions). On broader samples not selected for O5/O7 (general screening `0/21`; focused screening `-1/24`), no net gain was observed. Plausible hypotheses include task-class specificity of O5/O7 errors, regression to the mean after targeted selection, and single-repetition variance on mixed tasks.

## 9. Limitations and Three-Level Conclusions

### Limitations
- Single repetition per task in both screening phases and low power in `persistent_fail` (`n = 10` of `65`).
- Small per-application counts in each screening sample.
- Reference populations (`297` eligible; `79` margin subpopulation) do not provide a direct estimate for the full 361-task benchmark.
- The 55 E1 confirmation tasks were never executed and remain excluded.

### Conclusions
1. **Supported**: `Spec-Anchor` produced a favorable paired signal on the targeted O5/O7 pilot micro-set (`5/11` vs. `2/11`, `0` regressions), but failed the frozen screening criteria on the 24-task margin sample (`-1/24` net, `5` regressions, `+45.66%` overhead on 23 complete-cost pairs), resulting in a formal **`STOP`** decision. `RO-ACI` failed pilot criteria (`+1/11` net, `2/2` regressions on `A0=SUCCESS`) and was stopped.
2. **Not demonstrated**: Any general net improvement of `Spec-Anchor` or `RO-ACI` over `A0-pkgfix3` on OSWorld-Verified, or any statistically reliable gain on the 79-task margin population (reweighted 95% CI `[-0.1017, +0.3548]`).
3. **Undetermined**: Causal attribution of the 9 discordant focused-screening pairs (trajectories not read), performance on the 55 unexecuted E1 tasks, and the broader potential of alternative read-only interfaces outside this `RO-ACI` prototype.
