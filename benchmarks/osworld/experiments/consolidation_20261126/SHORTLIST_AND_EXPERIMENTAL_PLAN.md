# Shortlist, Stratified Power Analysis, and Three-Stage Experimental Plan

## 1. Shortlist (Maximum Two Levers + One Reserve)

| Priority | Lever | Arm Definition | Core Hypothesis | Expected Effect & Uncertainty | Risk & Contamination |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **Primary (Lever 1)** | **`e1card2`** | Frozen `E1C2_CARD` (`arms.py`, lines 62–66), same `computer` tool and 100-step budget. | Providing factual Openbox/no-GNOME environment facts + terminal `gsettings`/`dconf` probe rule + strict no-workaround `[INFEASIBLE]` clause improves pass rate in `mechanism_applicable` (`N=47`, `13.0%` of benchmark) without harming `no_harm` (`N=314`, `87.0%`). | Within `mechanism_applicable`: `+20` to `+35 pp` (exploratory `X10`: `+16 pp` on `10` shared `classF`). Reweighted 361-task benchmark estimate: **`+1.5` to `+3.5 pp`** (`SE` bounded by stratified design). Cost delta: `~0%`. | Low harm risk (`30/30` infeasible, `59/60` controls in `X10`). `0/55` E1 tasks in Phase 3 design sets. |
| **Secondary (Lever 2, conditional on user approval)** | **`A0-clean-H1`** | Declared arm adding the 3-sentence tool-surface prohibition (`Use only computer and permitted MCP resource functions; do not call clock, apply_patch, file_change, or exec`). | Preventing accidental Codex built-in tool calls (`44/521` baseline failures) allows the official evaluator to score runs that otherwise default to `0` (`40/71` = `56.3%` pass rate on non-violating runs). | Full benchmark: **`+1.1` to `+1.6 pp`** (ceiling `+2.46 pp`). Cost delta: `~0%`. | Minimal harm risk; must be evaluated as a declared arm, never silently merged into `A0-pkgfix3`. |
| **Reserve** | **`e1card2 + H2` (`DISPLAY=:99`)** | `e1card2` plus factual note that guest X display is `:99`. | Activated only if Stage 1 shows `DISPLAY=:0` errors remain a documented cause of `FAILURE`. | `+0.1` to `+0.5 pp`. | Very low. |

### What Results Would Change This Choice
- If `e1card2` yields `< +2` net recoveries on fresh `mechanism_applicable` tasks or `>= 1` false `DONE` on infeasible sentinels in Stage 1 -> **STOP `e1card2`**.
- If `A0-clean-H1` fails to reduce tool-surface violations by `>= 70%` -> **STOP prompt-only `H1`**.
- If both succeed in Stage 1 -> evaluate declared combination `e1card2 + A0-clean-H1` in Stage 2/3.

---

## 2. Stratified Design, Benchmark Reweighting, and Exact Per-Stratum Power

### Why a Stratified Stage 2 + E1 Confirmation Design Is Necessary
Computing exact two-sided McNemar power (`build_consolidation_tables.py` -> `exposure_summary.json`) demonstrates what is and is not detectable in each stratum:

| Stage & Stratum | Tasks (`n`) | `p10` (Recovery) | `p01` (Regression) | Exact Two-Sided McNemar Power | Interpretation |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Stage 2: `mechanism_applicable`** (`1` rep) | `20` | `0.35` | `0.02` | **`0.6189`** | Detectable strong mechanism signal (reaches `> 0.85` with `2` reps or lower noise). |
| **Stage 2: `mechanism_applicable`** (`1` rep, mod.) | `20` | `0.25` | `0.03` | `0.2563` | Underpowered for `p < 0.05` alone; requires paired CI + mechanism telemetry. |
| **Stage 2: `no_harm`** (detect `20%` harm) | `20` | `0.02` | `0.20` | `0.1469` | Serves as a monotone no-harm screen (threshold: `<= 1` regression). |
| **Stage 3: E1 `mechanism_applicable` only** | **`5`** | `0.40` | `0.02` | **`0.0000`** | **Mathematically impossible** to reach `p < 0.05` on `n = 5` (`2 * 0.5^5 = 0.0625`). E1 alone **cannot** test the mechanism. |
| **Stage 3: E1 full (`55` tasks, `1` rep, `+4 pp`)** | `55` | `0.05` | `0.01` | `0.0353` | Underpowered for small population effects; primary role is bounded paired CI + no-harm confirmation. |
| **Stage 3: E1 full (`55` tasks, `1` rep, `+8 pp`)** | `55` | `0.10` | `0.02` | `0.2388` | Secondary exact McNemar only. |

### Stratified Reweighted Benchmark Estimator (`N = 361`)
With `W_mech = 47 / 361 = 0.1302` and `W_noharm = 314 / 361 = 0.8698`, the stratified benchmark gain estimate from Stage 2 (`n_mech = 20`, `n_noharm = 20`) is:
- $\hat{\Delta}_{\text{bench}} = W_{\text{mech}} \cdot \hat{\Delta}_{\text{mech}} + W_{\text{noharm}} \cdot \hat{\Delta}_{\text{noharm}}$
- $\text{SE}_{\text{bench}} = \sqrt{W_{\text{mech}}^2 \cdot \text{SE}_{\text{mech}}^2 + W_{\text{noharm}}^2 \cdot \text{SE}_{\text{noharm}}^2}$
- Example: if $\hat{\Delta}_{\text{mech}} = +0.25$ ($\text{SE}_{\text{mech}} \approx 0.097$) and $\hat{\Delta}_{\text{noharm}} = 0.00$ ($\text{SE}_{\text{noharm}} \approx 0.050$), then $\hat{\Delta}_{\text{bench}} = +3.26\text{ pp}$ with $\text{SE}_{\text{bench}} \approx 4.53\text{ pp}$ (dominated by `no_harm` weight `0.8698`). Combining Stage 2 `no_harm` (`n=20`) with Stage 3 E1 `no_harm` (`n=50`, `partially_exposed_E1`) shrinks $\text{SE}_{\text{noharm}}$ substantially while keeping Stage 2 and Stage 3 reported separately.

---

## 3. Historical Cost Estimates (From 640 Non-E1 `pkgfix3` Runs) and Three-Stage Plan

Non-E1 historical `A0` `pkgfix3` per-episode API-equivalent costs (`exposure_summary.json`):
- `mechanism_applicable` (`n = 112` runs): mean **`$1.516`** (`95% CI [$1.207, $1.864]`), median `$0.717`, IQR `[$0.309, $1.933]`.
- `no_harm` (`n = 528` runs): mean **`$1.322`** (`95% CI [$1.158, $1.495]`), median `$0.642`, IQR `[$0.295, $1.494]`.
- Overall (`n = 640` runs): mean **`$1.356`** (`95% CI [$1.208, $1.514]`), median `$0.645`.

*Planned API-eq budgets are planning thresholds, never mid-turn hard caps; every launch enforces admission reserve (`$2.50` API-eq, `$0.15` Daytona) and pre-block `wham/usage` quota checks (`5h_used < 85%`, `week_used < 90%` where readable; `week_used=None` is never treated as unlimited).*

| Stage | Task Allocation & Reuse Policy | Base Runs (+Max Relaunch) | Expected API Cost (95% CI from Historical Data) | Planned API Budget / Daytona Cap | Continuation / Stop Criteria |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Stage 1: Mechanistic Pilot** | **`12` tasks**: `6` fresh `mechanism_applicable` (`baseline_only`) + `4` fresh `no_harm` (`baseline_only`) + `2` declared-reuse infeasible sentinels (`infeasible` set). `2` arms (`A0` vs `e1card2`; `+12` runs if `A0-clean-H1` approved). | `24` (+3) [or `36` (+4) for 3 arms] | **`$34.1`** (`[$28.4, $40.4]`) for 2 arms | **`$50`** / **`$1.20`** (2 arms) | **Proceed**: `>= 10/12` valid pairs, `>= +2` net recoveries in `mechanism_applicable` with verified `gsettings`/terminal mechanism, `0` false `DONE` on infeasible, overhead `<= +15%`. |
| **Stage 2: Stratified Screening** | **`40` tasks**: `20` `mechanism_applicable` (**`13` remaining fresh `baseline_only` + `7` declared reuse** from `used_for_evaluation` non-E1, never used to design `e1card2`) + `20` fresh `no_harm` (`baseline_only`). `2` arms, `1` rep. | `80` (+8) | **`$113.5`** (`[$94.6, $134.4]`) | **`$155`** / **`$3.50`** | **Proceed to E1**: `>= 34/40` valid pairs, `>= +3` net recoveries in `mechanism_applicable`, `<= 1` regression in `no_harm`, overhead `<= +15%`. **Stop**: `<= 0` net in `mechanism_applicable` or `>= 3` regressions in `no_harm`. |
| **Stage 3: E1 Confirmation (`55` tasks)** | All **`55` `partially_exposed_E1`** tasks (`5` `mechanism_applicable`, `50` `no_harm`). `2` arms × `1` rep (`110` runs) or `2` reps (`220` runs). | `110` (+8) [1 rep] or `220` (+15) [2 reps] | 1 rep: **`$147.4`** (`[$128.0, $168.1]`)<br>2 reps: **`$294.7`** (`[$256.0, $336.2]`) | 1 rep: **`$195`** / **`$4.50`**<br>2 reps: **`$380`** / **`$8.50`** | **Deliverables**: (1) paired per-task mean diff + 95% CI, (2) no-harm count on `50` `no_harm` E1 tasks, (3) stratified benchmark reweighted estimate combining Stage 2 + Stage 3 (reported separately and together), (4) complete-cost overhead. |

### Total 2-Arm Planned Budget
- **Lean path (`1`-rep E1, `214` base runs)**: Expected **`$295.0`** (`95% CI [$251.0, $342.9]`), planned budget **`$400`** API-eq + **`$9.20`** Daytona.
- **Full path (`2`-rep E1, `324` base runs)**: Expected **`$442.3`** (`95% CI [$379.0, $511.0]`), planned budget **`$585`** API-eq + **`$13.20`** Daytona.

---

## 4. Decisions Required from the User Before Stage 1

1. **Target deadline**: Confirm deadline (`[____]`) to choose between `1`-rep E1 (`214` runs) and `2`-rep E1 (`324` runs).
2. **Maximum API-equivalent budget**: Confirm total cap (`[____] USD`) and Stage 1 authorization (`$50` for 2 arms, `$75` for 3 arms).
3. **Authorized accounts**: Confirm authorized accounts (`gpt1`, `gpt2` if weekly quota has reset) for fresh read-only probes.
4. **`A0-clean-H1` approval**: Confirm `[yes/no]` whether to include `A0-clean-H1` as a declared arm alongside `e1card2`, or run `e1card2` alone vs. `A0-pkgfix3`.
5. **Declared reuse in Stage 2**: Confirm approval of the `7` declared-reuse `mechanism_applicable` tasks from `used_for_evaluation` (non-E1, never used to design `e1card2`) to reach `n_mech = 20`.
