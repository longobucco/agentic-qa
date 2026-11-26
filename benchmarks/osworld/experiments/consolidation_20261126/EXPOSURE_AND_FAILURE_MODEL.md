# 361-Task Exposure Registry and Consolidated Failure Model

## 1. 361-Task Exposure Registry (Stratified by Mechanism Applicability)

Generated programmatically from frozen metadata, manifests, and `tentativi.csv` (`benchmarks/osworld/experiments/arl_audit/build_consolidation_tables.py` -> `exposure_registry_361.csv`, `exposure_summary.json`). No raw trajectories or `result.json` files of the 55 E1 tasks were opened.

### Static-Property Verification of `mechanism_applicable` and Sub-Bucket Mapping to `E1C2_CARD`
Each of the `361` tasks is assigned to one of two operational strata by `is_mech_applicable_static(app, evaluator_func)` using **only static OSWorld task specification fields** (`app` and `evaluator_func` from `task.csv`), with **zero dependence on `A0` outcomes** (`slot_validi`, `success`, `failure`, `profilo` are never read by the stratum function; verified in `exposure_summary.json -> mechanism_definition_verification`).

Mapping each sub-bucket of `mechanism_applicable` (`N = 47` total; `n = 34` non-E1, non-design) strictly to the literal clauses of `E1C2_CARD` (`benchmarks/osworld/arms.py`, lines 15–24 and 62–66) — **without referencing `A0` outcomes**:

| Sub-Bucket | Total (`N=47`) | In `n=34` Test (`fresh / eval`) | Literal `E1C2_CARD` Clause Applicability | Pre-Registered Role in `n=34` Analysis |
| :--- | :---: | :---: | :--- | :--- |
| **`os`** | `31` | `21` (`14` / `7`; `20` `e1card2`-indep., `3` infeasible) | **Direct (Primary target).** Directly addressed by all three core clauses: (1) minimal Openbox session (no GNOME Shell/panel/Settings app), (2) terminal fallback via `gsettings`/`dconf` and config files, (3) direct terminal probe before `[INFEASIBLE]` + no-workaround refusal. | **Pre-registered PRIMARY analysis** (Pairs 1–21; primary independent cut `n=20`, fresh `n=14`). Note: most likely frequentist outcome is **`INCONCLUSIVE`** (never negative); reported with Bayesian skeptical-prior posterior and process measures. |
| **`base_setup` (VLC)** | `11` | `8` (`5` / `3`; `7` `e1card2`-indep., `0` infeasible) | **Partial / Indirect.** OSWorld static bucket for VLC tasks (`related_apps=vlc`). VLC has its own GUI (`Prefer the graphical interface whenever it is available`), so the Openbox/no-GNOME and `gsettings`/`dconf` clauses do not directly apply. Only secondary clauses (*"applications through their own configuration files"*, e.g. `vlcrc`, and no-workaround `[INFEASIBLE]` rule) can apply. | **Secondary analysis** (Pairs 22–29), reported separately to quantify dilution vs. `os`. |
| **`active-tab` (`chrome`, `libreoffice_calc`)** | `5` | `5` (`1` / `4`; `3` `e1card2`-indep., `0` infeasible) | **None / Incidental.** Included solely via static evaluator keyword `is_expected_active_tab`. None of `E1C2_CARD`'s clauses (Openbox, `gsettings`/`dconf`, config files, `[INFEASIBLE]` probe) address checking active browser tabs (`e135df7c` is also a broken checker). Expected treatment effect $\Delta \approx 0$. | **Secondary NEGATIVE CONTROL** (Pairs 30–34, expected difference = `0`). |

- **`no_harm`** (`N = 314`, `87.0%` of benchmark): all remaining application tasks and infeasible tasks.

### Exposure Status by Stratum (`361` Tasks)

| Exposure Status | `mechanism_applicable` (`N=47`) | `no_harm` (`N=314`) | Total (`N=361`) | Operational Meaning |
| :--- | :---: | :---: | :---: | :--- |
| `used_for_design` | `8` | `42` | `50` | Phase 3 design sets (`classF`, `classP`, `infeasible`), 3-arm pilot, smoke, or ARL calibration. |
| `used_for_evaluation` | `14` | `125` | `139` | Phase 3 controls/held-outs (`controls`, `heldoutH/P/Psat/C/Csat`), general/focused screening, or ARL verification. |
| `baseline_only` (non-E1, fresh) | **`19`** | **`96`** | **`115`** | Present in frozen `pkgfix2` baseline (`>= 1` valid slot) and never used in any Phase 3 arm set, pilot, screening, or ARL audit. |
| `partially_exposed_E1` | **`5`** | **`50`** | **`55`** | Confirmation set `E1`: **partially exposed** (executed in `pkgfix2` baseline: `34 sempre_success`, `8 misti`, `13 sempre_failure`; `54/55` in `protocol361img3_official` `A0`), but `0/55` in Phase 3 design sets, pilot, screenings, or ARL audit. |
| `unexposed` | `1` | `1` | `2` | Zero valid baseline slots and never used in any downstream set. |

### Breakdown of the `34` Non-E1, Non-Design `mechanism_applicable` Tasks (`20` Fresh/Unexposed + `14` Evaluation-Used)

#### A. Fresh or Unexposed Subgroup (`n = 20`: `19` `baseline_only` + `1` `unexposed`)
- **By application**: `os`: `14` (`13584542`, `23393935`, `2c9fc0de`, `37887e8c`, `4127319a`, `4d117223`, `5812b315`, `5c1075ca`, `5ced85fc`, `5ea617a3`, `6f56bf42`, `acb0f96b`, `b3d4a89c` [infeasible], `fe41f596` [infeasible]); `base_setup`: `5` (`5ac2891a`, `8f080098`, `aa4b5023`, `efcf0d81` [`unexposed`], `fba2c100`); `chrome`: `1` (`59155008`).
- **Prior card/arm exposure**: `0/20` executed with `e1card`, `e1card2`, `e1b2`, `code`, `Spec-Anchor`, or `RO-ACI` (`A0` baseline/replication only). **All `20` count as independent confirmation.**

#### B. Evaluation-Used Subgroup (`n = 14`: Per-Task Experiment and Arm Audit)
Verified against `phase3_sets.json`, `benchmarks/osworld/campaign_analysis/EXPERIMENTS.md`, `pilot_3arms/*manifest*.jsonl`, and `arl_audit/audit_set_frozen.json`. Any task previously executed with `e1card2` (or `e1b2`, which embeds `e1card2` verbatim) **does not count as independent confirmation** and is reported separately.

| Task ID | App | Evaluator | Phase 3 Set | Historical Experiments and Arms | Exposed to `e1card2` Text? | Independent Confirmation? |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `0d8b7de3` | `chrome` | `is_expected_active_tab` | — | `focused_screening` (`A0-pkgfix3`, `Spec-Anchor`); `protocol361img3` (`A0`) | No | **Yes** |
| `12086550` | `chrome` | `is_expected_active_tab_approximate` | `controls` | `X4` (`A0`), **`X5` (`e1card`)**, **`X10` (`e1card2`)**, **`X12` (`code`)**; `protocol361img3` (`A0`) | **Yes (`X10`, `X12`)** | **No** |
| `3f05f3b9` | `os` | `check_mp3_meta` | `heldoutC` | `X22` set (never executed); `general_screening` B2 (`A0-pkgfix3`, `Spec-Anchor`); `arl_verify` (offline `A0`); `protocol361img3` (`A0`) | No | **Yes** |
| `4783cc41` | `os` | `infeasible` | — | `focused_screening` (`A0-pkgfix3`, `Spec-Anchor`); `protocol361img3` (`A0`) | No | **Yes** |
| `48d05431` | `os` | `exact_match` | `heldoutC` | `X22` set (never executed); `protocol361img3` (`A0`) | No | **Yes** |
| `59f21cfb` | `base_setup` | `is_vlc_playing` | — | `general_screening` B1 (`A0-pkgfix3`, `Spec-Anchor`); `protocol361img3` (`A0`) | No | **Yes** |
| `69acbb55` | `os` | `check_include_exclude` | — | `general_screening` B2 (`A0-pkgfix3`, `Spec-Anchor`); `protocol361img3` (`A0`) | No | **Yes** |
| `8ba5ae7a` | `base_setup` | `is_vlc_recordings_folder` | `controls` | `X4` (`A0`), **`X5` (`e1card`)**, **`X10` (`e1card2`)**, **`X12` (`code`)**; `general_screening` B1 (`A0-pkgfix3`, `Spec-Anchor`); `protocol361img3` (`A0`) | **Yes (`X10`, `X12`)** | **No** |
| `a503b07f` | `os` | `compare_pdf_images` | `heldoutCsat` | `X22` set (never executed); `protocol361img3` (`A0`) | No | **Yes** |
| `a96b564e` | `chrome` | `is_expected_active_tab` | — | `general_screening` B1 (`A0-pkgfix3`, `Spec-Anchor`); `protocol361img3` (`A0`) | No | **Yes** |
| `b337d106` | `os` | `check_include_exclude` | `heldoutCsat` | `X22` set (never executed); `protocol361img3` (`A0`) | No | **Yes** |
| `b6781586` | `os` | `is_utc_0` | `controls` | `X4` (`A0`), **`X5` (`e1card`)**, **`X10` (`e1card2`)**, **`X12` (`code`)**; `protocol361img3` (`A0`) | **Yes (`X10`, `X12`)** | **No** |
| `bba3381f` | `base_setup` | `is_vlc_playing` | — | `arl_verify` (offline `A0` replay); `protocol361img3` (`A0`) | No | **Yes** |
| `e135df7c` | `libreoffice_calc` | `is_expected_active_tab`, `compare_htmls` | `heldoutP` | `X16` (`A0`, **`e1b2` = `e1card2` + evaluator para**; flagged broken checker in `F1`); `protocol361img3` (`A0`) | **Yes (`X16` `e1b2`)** | **No** |

- **Summary of the `34` tasks**: **`30` tasks are independent of `e1card2`** (`20` fresh/unexposed + `10` evaluation-only never executed with `e1card`/`e1card2`/`e1b2`/`code`), and **`4` tasks are prior `e1card2`/`e1b2`-exposed** (`12086550`, `8ba5ae7a`, `b6781586`, `e135df7c`) and are excluded from independent confirmation totals.
- **Fresh `no_harm` pool (`96` `baseline_only` + `1` `unexposed`)**: `chrome`: `35`, `libreoffice_calc`: `14`, `libreoffice_writer`: `12`, `vscode`: `11`, `gimp`: `10`, `libreoffice_impress`: `9`, `thunderbird`: `4`, `multiapps`: `1` (plus `1` `unexposed`).

### Source Limits
- Prior prose analysis documents (`ASTRA_ANALYSIS.md`, `BUG_REGISTER.md`, `EXPERIMENTS.md`) cite up to `235` task ID prefixes (`exposure_manifest.py`). Any candidate designed from a specific task trace must exclude that task from its own evaluation set.

---

## 2. Consolidated Failure Model (`521` Valid Baseline `FAILURE` Slots)

Sources: frozen `pkgfix2` snapshot (`1,788` valid slots of `1,805` planned; `1,267 SUCCESS` = `70.86%`, `521 FAILURE`), exact mechanical signals (`tentativi.csv`, `nb_F_strumenti_non_computer.csv`), and stratified prevalence audit (`n = 83` sampled failures in `nb_H_prevalenza_famiglia.csv`). Exact counts over `521` and sampled estimates over `n = 83` are never summed as independent gains.

| Mutually Exclusive Target Class | Exact Count (of `521` `pkgfix2` `FAILURE`s) | Sampled Share (`n = 83`, 95% CI) | Apps Affected | Confidence | Addressable at Fixed Model? & Required Information |
| :--- | :---: | :---: | :--- | :---: | :--- |
| **1. Unaddressable / Already Fixed in `pkgfix3`**<br>Evaluator rigidity/ambiguity, live web, `G1` XDG (`pkgfix3` fixed), `G2` LibreOffice save (`pkgfix3` fixed), broken sessions | • `40` slots (`9` tasks) `G1` XDG (`0%` -> `25/35` on `pkgfix3`)<br>• `11` broken sessions<br>• `8` false `DONE` on infeasible | • Evaluator: `20.9%` (`12.4–30.6%`)<br>• Ambiguity: `13.1%` (`2.6–24.6%`)<br>• Live web: `13.8%` (`6.0–23.0%`)<br>• `G1`: `9.6%`; `G2`: `4.8%`; Broken: `2.5%` | Chrome, Calc, Writer, Impress, GIMP, OS | High (exact) / Medium (sample) | **No** (evaluator/web/infeasible) or **already resolved by `pkgfix3` (`G1`, `G2`) / validity rule (`11` broken sessions)**. |
| **2. Protocol Artifacts (`A0-clean-H1`)**<br>Non-`computer` tool-surface violations (`clock`: 21; `apply_patch`/`file_change`: 14; `exec.<dynamic>`: 9); `DISPLAY=:0` (`G8`) | • **`44` `FAILURE` slots** (`8.45%` of `521`; `2.46 pp` of `1,788`) on **`23` tasks** (`19` non-E1 + `4` E1; evaluator never ran)<br>• `56` historical runs typed `DISPLAY=:0` | Tool surface: `9.9%` (`4.5–16.6%`, `8/83`) | Cross-app (`23` tasks: `5` `mech`, `18` `no_harm`) | **High** (exact mechanical) | **Yes (lower-priority declared arm on the `23` violation tasks)**: tool-surface prohibition contract. Exempting `clock` changes measurement, not capability. |
| **3. Environment-Assumption Mismatch**<br>Minimal Openbox desktop (no GNOME Shell/Settings); agent declares `FAIL` instead of `gsettings`/`dconf` or config files | • **`30` slots** with `gsettings`/`dconf` checker (`0/30` pass; `28` `FAIL`) | Openbox/env mismatch: `8.2%` (`3.2–13.9%`, `7/83`) | OS settings, desktop config (`47` tasks in `mechanism_applicable`) | **High** (verified in `X5`/`X10`) | **Yes**: factual environment capability card (`e1card2`) documenting Openbox and terminal `gsettings`/`dconf` probe before `[INFEASIBLE]`. |
| **4. Premature `DONE` Content Errors (Agent)**<br>`O5` minimality; `O7` missing execution/path/verification | Upper envelope: `389` `DONE` failures on feasible tasks (includes evaluator/web/G1/G2); `29` had `reward >= 0.9` | • `O5`: `9.7%` (`2.6–17.8%`)<br>• `O7`: `7.3%` (`2.4–13.1%`)<br>• Agent class: `15.8%` (`7.7–25.1%`) | Calc, Writer, Impress, GIMP, VS Code | Medium (sample) | **Not demonstrated by tested lightweight interventions** (`Spec-Anchor`, `RO-ACI`, `ARL v1`). Further lightweight approaches remain unproven rather than proven impossible. |
| **5. Other / Undetermined**<br>Mixed causes and remaining feasible `FAIL` give-ups | `124` `FAIL` on feasible tasks (overlaps live web, Openbox, broken sessions) | Mixed class: `22.5%` (`11.5–33.7%`) | Cross-app | Low–Medium | Requires trajectory-level decomposition before proposing a mechanism. |
