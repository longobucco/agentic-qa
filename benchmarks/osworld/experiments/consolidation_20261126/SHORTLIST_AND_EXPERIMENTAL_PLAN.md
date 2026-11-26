# Shortlist, Stratified Power Analysis, and Pre-Registered Experimental Plan

## 1. Shortlist (Primary Lever + Lower-Priority Declared Arm + Reserve)

| Priority | Lever | Arm Definition | Scope & Hypothesis | Expected Effect & Uncertainty | Risk & Contamination |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **Primary (Lever 1)** | **`e1card2`** | Frozen `E1C2_CARD` (`arms.py`, lines 62–66), same `computer` tool and 100-step budget. | Pre-registered test on all `34` non-E1, non-design `mechanism_applicable` tasks (`20` fresh/unexposed + `14` eval-used, of which `10` are independent of `e1card2` and `4` are prior-exposed and reported separately), followed by `no_harm` (`n=20`) and `E1` (`n=55`). | Within `mechanism_applicable`: `+20` to `+35 pp` (exploratory `X10`: `+16 pp` on `10` shared `classF`). Reweighted 361-task benchmark estimate: **`+1.5` to `+3.5 pp`**. Cost delta: `~0%`. | Low harm risk (`30/30` infeasible, `59/60` controls in `X10`). `0/55` E1 tasks in Phase 3 design sets; `30/34` `mechanism_applicable` tasks never exposed to `e1card2`. |
| **Lower Priority (Lever 2, declared arm)** | **`A0-clean-H1`** | Declared arm adding the 3-sentence tool-surface prohibition (`Use only computer and permitted MCP resource functions; do not call clock, apply_patch, file_change, or exec`). | **Scoped strictly to the `23` tasks with historical tool-surface violations** (`44` `pkgfix2` `FAILURE` slots: `19` non-E1 + `4` E1). Never silently merged into `A0-pkgfix3`. Run only after primary `e1card2` testing (and deferring the `4` E1 tasks until E1 opens). | Reduction of violation rate on the `23` targeted tasks (`40/71` = `56.3%` pass rate on historical non-violating runs). Full-benchmark ceiling: `+2.46 pp`. Cost delta: `~0%`. | Minimal harm risk; `4` of the `23` tasks (`869de13e`, `d68204bf`, `e8172110`, `f7dfbef3`) belong to E1 and must not be touched prior to E1 confirmation. |
| **Reserve** | **`e1card2 + H2` (`DISPLAY=:99`)** | `e1card2` plus factual note that guest X display is `:99`. | Activated only if the primary `mechanism_applicable` test shows `DISPLAY=:0` errors remain a documented cause of `FAILURE`. | `+0.1` to `+0.5 pp`. | Very low. |

---

## 2. Stratified Power Analysis (`n = 34`, Subgroups, and Intra-Task Correlation $\rho$)

### A. Single-Repetition Exact Two-Sided McNemar Power ($R = 1$, $\alpha = 0.05$)
Generated programmatically in `build_consolidation_tables.py` -> `exposure_summary.json`:

| Stratum / Analysis Cut | Tasks (`n`) | `p10` (Recovery) | `p01` (Regression) | Exact Two-Sided McNemar Power | Interpretation |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Unified `mechanism_applicable` (full)** | **`34`** | `0.35` | `0.02` | **`0.9309`** | Well-powered for a strong mechanism effect (`+33 pp`). |
| **Unified `mechanism_applicable` (full, mod.)** | **`34`** | `0.25` | `0.03` | **`0.6239`** | Moderate power for `+22 pp`; paired CI + mechanism telemetry required. |
| **`mechanism_applicable` independent of `e1card2`** | **`30`** | `0.35` | `0.02` | **`0.8855`** | Primary independent confirmation cut (`20` fresh/unexposed + `10` eval-only non-`e1card2`). |
| **`mechanism_applicable` independent (mod.)** | **`30`** | `0.25` | `0.03` | **`0.5376`** | Moderate power on strictly `e1card2`-independent tasks. |
| **`mechanism_applicable` fresh/unexposed only** | **`20`** | `0.35` | `0.02` | **`0.6189`** | Reported separately; underpowered for moderate effects (`0.2563`). |
| **`no_harm` screen** (detect `20%` harm) | `20` | `0.02` | `0.20` | `0.1469` | Monotone no-harm screen (stop threshold: `>= 3` regressions). |
| **E1 `mechanism_applicable` only** | **`5`** | `0.40` | `0.02` | **`0.0000`** | **Mathematically impossible** to reach `p < 0.05` on `n = 5` (`2 * 0.5^5 = 0.0625`). E1 alone cannot test the mechanism. |
| **E1 full (`55` tasks, `1` rep, `+4 pp`)** | `55` | `0.05` | `0.01` | `0.0353` | Underpowered for small population effects; primary role is bounded paired CI + no-harm confirmation. |
| **E1 full (`55` tasks, `1` rep, `+8 pp`)** | `55` | `0.10` | `0.02` | `0.2388` | Secondary exact McNemar only. |

### B. Multi-Repetition Power Under Intra-Task Correlation $\rho$ ($R = 2$ Repetitions)
Repeating the same task $R = 2$ times does **not** double the effective sample size when task outcomes are correlated across runs. With intra-task correlation $\rho$ of paired differences $d_{i,r} = Y_{i,r}^{\text{card}} - Y_{i,r}^{A0}$, the design effect is $\text{DEFF} = 1 + (R - 1)\rho$ and the effective sample size is $N_{\text{eff}} = (N \cdot R) / \text{DEFF}$ (two-sided normal approximation, $\alpha = 0.05$, `exposure_summary.json -> clustered_power_r2_table`):

| Design ($N$ tasks, $R=2$) | Effect ($\Delta = p_{10} - p_{01}$) | $\rho = 0.0$ ($N_{\text{eff}} = 2N$) | $\rho = 0.5$ ($\text{DEFF}=1.5$) | $\rho = 0.8$ ($\text{DEFF}=1.8$) | $\rho = 1.0$ ($N_{\text{eff}} = N$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`mechanism_applicable` ($N=34$, $R=2$)** | `+22 pp` (`0.25` vs `0.03`) | `0.9648` (`N_eff=68.0`) | `0.8682` (`N_eff=45.3`) | `0.8023` (`N_eff=37.8`) | `0.7598` (`N_eff=34.0`) |
| **E1 full ($N=55$, $R=2$)** | `+8 pp` (`0.10` vs `0.02`) | `0.7018` (`N_eff=110.0`) | `0.5290` (`N_eff=73.3`) | `0.4585` (`N_eff=61.1`) | `0.4210` (`N_eff=55.0`) |
| **E1 full ($N=55$, $R=2$)** | `+4 pp` (`0.05` vs `0.01`) | `0.4115` (`N_eff=110.0`) | `0.2941` (`N_eff=73.3`) | `0.2533` (`N_eff=61.1`) | `0.2327` (`N_eff=55.0`) |

**Design implication**: Because OSWorld tasks exhibit high within-task determinism ($\rho \approx 0.7\text{–}0.8$ in `pkgfix2` where most tasks are `0/5` or `5/5`), adding a second repetition on E1 (`+110` runs, `+\$148.5` expected) yields only modest power gain (`0.2533` vs `0.2327` at `+4 pp`). Investing runs in unique tasks (`n = 34` `mechanism_applicable` at $R = 1$) dominates repeating fewer tasks.

### C. Stratified Reweighted Benchmark Estimator ($N = 361$)
With static stratum weights $W_{\text{mech}} = 47 / 361 = 0.1302$ and $W_{\text{noharm}} = 314 / 361 = 0.8698$:
- $\hat{\Delta}_{\text{bench}} = W_{\text{mech}} \cdot \hat{\Delta}_{\text{mech}} + W_{\text{noharm}} \cdot \hat{\Delta}_{\text{noharm}}$
- $\text{SE}_{\text{bench}} = \sqrt{W_{\text{mech}}^2 \cdot \text{SE}_{\text{mech}}^2 + W_{\text{noharm}}^2 \cdot \text{SE}_{\text{noharm}}^2}$
- Combining `mechanism_applicable` (`n = 30` independent, plus `n = 34` full sensitivity) with `no_harm` (`n = 20` fresh, plus `n = 50` E1 `no_harm` reported separately and combined) bounds $\text{SE}_{\text{bench}}$ while maintaining strict separation between independent confirmation and prior-exposed subsets.

---

## 3. Restructured Pre-Registered Experimental Plan and Historical Cost Intervals

Non-E1 historical `A0` `pkgfix3` per-episode API-equivalent costs (`n = 640` runs classified by `is_mech_applicable_static`, `exposure_summary.json`):
- `mechanism_applicable` (`n = 110` runs): mean **`$1.4105`** (`95% CI [$0.9729, $1.9567]`), median `$0.4978`, IQR `[$0.2769, $1.1744]`.
- `no_harm` (`n = 530` runs): mean **`$1.3443`** (`95% CI [$1.1922, $1.4976]`), median `$0.7146`, IQR `[$0.2961, $1.5729]`.

*Planned API-eq budgets are planning thresholds, never mid-turn hard caps; every launch enforces admission reserve (`$2.50` API-eq, `$0.15` Daytona) and pre-block `wham/usage` quota checks (`5h_used < 85%`, `week_used < 90%` where readable; `week_used=None` is never treated as unlimited).*

| Phase | Scope, Design & Reporting Structure | Base Runs (+Max Relaunch) | Expected API Cost (95% CI) | Planned API Budget / Daytona Cap | Continuation / Stop Criteria |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **0. Technical Smoke** | **`2–3` unanalyzed runs** (excluded from all outcome statistics) verifying `e1card2` wiring, `arms.py` hash, Daytona image digest, and manifest logging. | `2–3` (0) | **`$4.2`** (`[$2.9, $5.9]`) | **`$6`** / **`$0.20`** | Clean plumbing, valid `eval.json`, zero infra errors, expected prompt hash recorded. |
| **1. Unified `mechanism_applicable` Test (Primary)** | All **`34` non-E1, non-design `mechanism_applicable` tasks**, `A0-pkgfix3` vs `e1card2`, `1` rep, **balanced arm order** (`17` AB / `17` BA stratified across fresh and eval-used), **mid-run integrity checkpoint after `17` pairs (`34` runs)**.<br>**Mandatory separate reporting**: (i) `20` fresh/unexposed, (ii) `14` eval-used split into `10` independent of `e1card2` vs `4` prior `e1card2`/`e1b2`-exposed (`12086550`, `8ba5ae7a`, `b6781586`, `e135df7c` — excluded from independent confirmation), (iii) `30` total independent of `e1card2`, (iv) `34` full. | `68` (+6) | **`$95.9`** (`[$66.2, $133.1]`) | **`$145`** / **`$3.00`** | **Mid-run checkpoint (`17` pairs)**: abort only on infra/harness defect or `>= 1` false `DONE` on infeasible tasks (`b3d4a89c`, `fe41f596`, `4783cc41`).<br>**Proceed to No-Harm/E1**: `>= 28/34` valid pairs (`>= 25/30` independent), `>= +3` net recoveries on the `30` `e1card2`-independent tasks (with positive signal in the `20` fresh/unexposed), `0` false `DONE` on infeasible, overhead `<= +15%`. **Stop**: `<= 0` net on the `30` independent tasks. |
| **2. `no_harm` Stratum Screen** | **`20` fresh `no_harm` tasks** (`baseline_only`, stratified across apps), `A0-pkgfix3` vs `e1card2`, `1` rep, balanced order. | `40` (+4) | **`$53.8`** (`[$47.7, $59.9]`) | **`$75`** / **`$1.80`** | **Proceed to E1**: `>= 17/20` valid pairs, `<= 1` regression, overhead `<= +15%`. **Stop**: `>= 3` regressions. |
| **3. E1 Confirmation (`55` tasks)** | All **`55` `partially_exposed_E1`** tasks (`5` `mechanism_applicable`, `50` `no_harm`), `A0-pkgfix3` vs `e1card2`, `1` rep (`110` runs) or `2` reps (`220` runs, subject to $\rho$-adjusted power trade-off). | `110` (+8) [1 rep] or `220` (+15) [2 reps] | 1 rep: **`$148.5`** (`[$129.0, $169.3]`)<br>2 reps: **`$297.1`** (`[$257.9, $338.7]`) | 1 rep: **`$195`** / **`$4.50`**<br>2 reps: **`$385`** / **`$8.50`** | **Deliverables**: (1) paired per-task mean diff + 95% CI, (2) no-harm count on `50` `no_harm` E1 tasks, (3) stratified benchmark reweighted estimate (separate and combined), (4) complete-cost overhead. |
| **4. Lower-Priority Declared Arm: `A0-clean-H1`** | **Only the `23` tasks with historical tool-surface violations** (`A0-pkgfix3` vs `A0-clean-H1`, `1` rep). Executed **after** primary `e1card2` evaluation: `19` non-E1 tasks (`38` runs) first; the `4` E1 tasks (`869de13e`, `d68204bf`, `e8172110`, `f7dfbef3`, `8` runs) only if/when E1 opens. | `38` (+4) [non-E1] or `46` (+4) [all `23`] | Non-E1: **`$51.7`** (`[$43.1, $61.5]`)<br>All `23`: **`$62.5`** (`[$52.6, $73.5]`) | Non-E1: **`$70`** / **`$1.70`**<br>All `23`: **`$85`** / **`$2.00`** | **Success**: `>= 70%` reduction in tool-surface violations relative to paired `A0-pkgfix3` with `<= 1` regression and `<= +5%` cost overhead. |

### Total Planned Budget (Primary `e1card2` Path: Phases 0–3)
- **Lean path (`1`-rep E1, `221` base runs)**: Expected **`$302.5`** (`95% CI [$245.8, $368.2]`), planned budget **`$421`** API-eq + **`$9.50`** Daytona.
- **Full path (`2`-rep E1, `331` base runs)**: Expected **`$451.0`** (`95% CI [$374.7, $537.5]`), planned budget **`$611`** API-eq + **`$13.50`** Daytona.
- **Optional lower-priority `A0-clean-H1` (`19` non-E1 / `23` all)**: `+$70` / `+$85` planned API-eq.

---

## 4. Inputs Required Before Any Run or Sandbox Launch

1. **Target deadline**: Confirm deadline (`[____]`) to fix `1`-rep vs. `2`-rep E1 (given $\rho$-adjusted diminishing returns).
2. **Maximum API-equivalent budget**: Confirm total cap (`[____] USD`) and authorization for Phase 0 + Phase 1 (`$151` planned API-eq for smoke + `34` `mechanism_applicable` tasks).
3. **Authorized accounts**: Confirm authorized accounts (`gpt1`, `gpt2`, etc.) for read-only quota probes prior to launch.
4. **`A0-clean-H1` priority confirmation**: Confirm whether to keep `A0-clean-H1` (`23` violation tasks, `19` non-E1 first) queued as a lower-priority declared arm after `e1card2`.
