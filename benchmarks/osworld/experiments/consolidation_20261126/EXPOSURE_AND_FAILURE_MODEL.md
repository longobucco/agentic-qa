# 361-Task Exposure Registry and Consolidated Failure Model

## 1. 361-Task Exposure Registry (Stratified by Mechanism Applicability)

Generated programmatically from frozen metadata and manifests (`benchmarks/osworld/experiments/arl_audit/build_consolidation_tables.py` -> `exposure_registry_361.csv`, `exposure_summary.json`). No raw trajectories or `result.json` files of the 55 E1 tasks were opened.

Each of the `361` tasks is assigned to one of two operational strata using metadata only (`app` and `evaluator_func` in `task.csv`):
- **`mechanism_applicable`** (`N = 47`, `13.0%` of benchmark): tasks in `os` or `base_setup`, or with settings/environment evaluators (`gsettings`, `dconf`, `gnome`, `xdg`, shell/command checks).
- **`no_harm`** (`N = 314`, `87.0%` of benchmark): all remaining application tasks and infeasible tasks.

### Exposure Status by Stratum (`361` Tasks)

| Exposure Status | `mechanism_applicable` (`N=47`) | `no_harm` (`N=314`) | Total (`N=361`) | Operational Meaning |
| :--- | :---: | :---: | :---: | :--- |
| `used_for_design` | `8` | `42` | `50` | Phase 3 design sets (`classF`, `classP`, `infeasible`), 3-arm pilot, smoke, or ARL calibration. |
| `used_for_evaluation` | `14` | `125` | `139` | Phase 3 controls/held-outs (`controls`, `heldoutH/P/Psat/C/Csat`), general/focused screening, or ARL verification. |
| `baseline_only` (non-E1, fresh) | **`19`** | **`96`** | **`115`** | Present in frozen `pkgfix2` baseline (`>= 1` valid slot) and never used in any Phase 3 arm set, pilot, screening, or ARL audit. |
| `partially_exposed_E1` | **`5`** | **`50`** | **`55`** | Confirmation set `E1`: **partially exposed** (executed in `pkgfix2` baseline: `34 sempre_success`, `8 misti`, `13 sempre_failure`; `54/55` in `protocol361img3_official` `A0`), but `0/55` in Phase 3 design sets, pilot, screenings, or ARL audit. |
| `unexposed` | `1` | `1` | `2` | Zero valid baseline slots and never used in any downstream set. |

### Fresh (`baseline_only` non-E1) Pool by Stratum and Application

- **`mechanism_applicable` fresh (`19` tasks + `1` `unexposed`)**: `os`: `14`, `base_setup`: `4`, `chrome`: `1`.
- **`no_harm` fresh (`96` tasks + `1` `unexposed`)**: `chrome`: `35`, `libreoffice_calc`: `14`, `libreoffice_writer`: `12`, `vscode`: `11`, `gimp`: `10`, `libreoffice_impress`: `9`, `thunderbird`: `4`, `multiapps`: `1`.
- **Reusable `used_for_evaluation` non-E1 `mechanism_applicable` pool (`14` tasks)**: `os`: `7`, `chrome`: `3`, `base_setup`: `3`, `libreoffice_calc`: `1`. Because only `19` fresh `mechanism_applicable` tasks exist, allocating `6` to Stage 1 leaves `13` fresh tasks for Stage 2; reaching `n_mech = 20` in Stage 2 requires a **declared reuse of `7` tasks** from this `used_for_evaluation` pool (never used to design `e1card2`, exposure risk explicitly logged).

### Source Limits
- Prior prose analysis documents (`ASTRA_ANALYSIS.md`, `BUG_REGISTER.md`, `EXPERIMENTS.md`) cite up to `235` task ID prefixes (`exposure_manifest.py`). Any candidate designed from a specific task trace must exclude that task from its own evaluation set.

---

## 2. Consolidated Failure Model (`521` Valid Baseline `FAILURE` Slots)

Sources: frozen `pkgfix2` snapshot (`1,788` valid slots of `1,805` planned; `1,267 SUCCESS` = `70.86%`, `521 FAILURE`), exact mechanical signals (`nb_G_segnali_esatti.csv`, `nb_F_terminazione.csv`, `nb_F_strumenti_non_computer.csv`), and stratified prevalence audit (`n = 83` sampled failures in `nb_H_prevalenza_famiglia.csv`). Exact counts over `521` and sampled estimates over `n = 83` are never summed as independent gains.

| Mutually Exclusive Target Class | Exact Count (of `521` `pkgfix2` `FAILURE`s) | Sampled Share (`n = 83`, 95% CI) | Apps Affected | Confidence | Addressable at Fixed Model? & Required Information |
| :--- | :---: | :---: | :--- | :---: | :--- |
| **1. Unaddressable / Already Fixed in `pkgfix3`**<br>Evaluator rigidity/ambiguity, live web, `G1` XDG (`pkgfix3` fixed), `G2` LibreOffice save (`pkgfix3` fixed), broken sessions | • `40` slots (`9` tasks) `G1` XDG (`0%` -> `25/35` on `pkgfix3`)<br>• `11` broken sessions<br>• `8` false `DONE` on infeasible | • Evaluator: `20.9%` (`12.4–30.6%`)<br>• Ambiguity: `13.1%` (`2.6–24.6%`)<br>• Live web: `13.8%` (`6.0–23.0%`)<br>• `G1`: `9.6%`; `G2`: `4.8%`; Broken: `2.5%` | Chrome, Calc, Writer, Impress, GIMP, OS | High (exact) / Medium (sample) | **No** (evaluator/web/infeasible) or **already resolved by `pkgfix3` (`G1`, `G2`) / validity rule (`11` broken sessions)**. |
| **2. Protocol Artifacts (`A0-clean`)**<br>Non-`computer` tool-surface violations (`clock`: 21; `apply_patch`/`file_change`: 14; `exec.<dynamic>`: 9); `DISPLAY=:0` (`G8`) | • **`44` `FAILURE` slots** (`8.45%` of `521`; `2.46 pp` of `1,788`) on **`23` tasks** (evaluator never ran)<br>• `56` historical runs typed `DISPLAY=:0` | Tool surface: `9.9%` (`4.5–16.6%`, `8/83`) | Cross-app (`23` tasks) | **High** (exact mechanical) | **Yes (declared hygiene arm)**: tool-surface prohibition contract and accurate `DISPLAY=:99` note. Exempting `clock` changes measurement, not capability. |
| **3. Environment-Assumption Mismatch**<br>Minimal Openbox desktop (no GNOME Shell/Settings); agent declares `FAIL` instead of `gsettings`/`dconf` or config files | • **`30` slots** with `gsettings`/`dconf` checker (`0/30` pass; `28` `FAIL`) | Openbox/env mismatch: `8.2%` (`3.2–13.9%`, `7/83`) | OS settings, desktop config (`47` tasks in `mechanism_applicable`) | **High** (verified in `X5`/`X10`) | **Yes**: factual environment capability card (`e1card2`) documenting Openbox and terminal `gsettings`/`dconf` probe before `[INFEASIBLE]`. |
| **4. Premature `DONE` Content Errors (Agent)**<br>`O5` minimality; `O7` missing execution/path/verification | Upper envelope: `389` `DONE` failures on feasible tasks (includes evaluator/web/G1/G2); `29` had `reward >= 0.9` | • `O5`: `9.7%` (`2.6–17.8%`)<br>• `O7`: `7.3%` (`2.4–13.1%`)<br>• Agent class: `15.8%` (`7.7–25.1%`) | Calc, Writer, Impress, GIMP, VS Code | Medium (sample) | **Not demonstrated by tested lightweight interventions** (`Spec-Anchor`, `RO-ACI`, `ARL v1`). Further lightweight approaches remain unproven rather than proven impossible. |
| **5. Other / Undetermined**<br>Mixed causes and remaining feasible `FAIL` give-ups | `124` `FAIL` on feasible tasks (overlaps live web, Openbox, broken sessions) | Mixed class: `22.5%` (`11.5–33.7%`) | Cross-app | Low–Medium | Requires trajectory-level decomposition before proposing a mechanism. |
