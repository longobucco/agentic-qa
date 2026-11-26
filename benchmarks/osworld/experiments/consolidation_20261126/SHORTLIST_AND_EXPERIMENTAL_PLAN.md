# Shortlist, Stratified Power Analysis, and Pre-Registered Experimental Plan

## 1. Shortlist (Primary Lever + Lower-Priority Declared Arm + Reserve)

| Priority | Lever | Arm Definition | Scope & Hypothesis | Expected Effect & Uncertainty | Risk & Contamination |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **Primary (Lever 1)** | **`e1card2`** | Frozen `E1C2_CARD` (`arms.py`, lines 62–66), same `computer` tool and 100-step budget. | Pre-registered test on all `34` non-E1, non-design `mechanism_applicable` tasks (`20` fresh/unexposed + `14` eval-used, of which `10` are independent of `e1card2` and `4` are prior-exposed and reported separately), followed by `no_harm` (`n=20`) and `E1` (`n=55`). | Within `mechanism_applicable`: `+20` to `+35 pp` (exploratory `X10`: `+16 pp` on `10` shared `classF`). Reweighted 361-task benchmark estimate: **`+1.5` to `+3.5 pp`**. Cost delta: `~0%`. | Low harm risk (`30/30` infeasible, `59/60` controls in `X10`). `0/55` E1 tasks in Phase 3 design sets; `30/34` `mechanism_applicable` tasks never exposed to `e1card2`. |
| **Lower Priority (Lever 2, declared arm)** | **`A0-clean-H1`** | Declared arm adding the 3-sentence tool-surface prohibition (`Use only computer and permitted MCP resource functions; do not call clock, apply_patch, file_change, or exec`). | **Scoped strictly to the `23` tasks with historical tool-surface violations** (`44` `pkgfix2` `FAILURE` slots: `19` non-E1 + `4` E1). Never silently merged into `A0-pkgfix3`. Run only after primary `e1card2` testing (and deferring the `4` E1 tasks until E1 opens). | Reduction of violation rate on the `23` targeted tasks (`40/71` = `56.3%` pass rate on historical non-violating runs). Full-benchmark ceiling: `+2.46 pp`. Cost delta: `~0%`. | Minimal harm risk; `4` of the `23` tasks (`869de13e`, `d68204bf`, `e8172110`, `f7dfbef3`) belong to E1 and must not be touched prior to E1 confirmation. |
| **Reserve** | **`e1card2 + H2` (`DISPLAY=:99`)** | `e1card2` plus factual note that guest X display is `:99`. | Activated only if the primary `mechanism_applicable` test shows `DISPLAY=:0` errors remain a documented cause of `FAILURE`. | `+0.1` to `+0.5 pp`. | Very low. |

---

## 2. Stratified Power Analysis (`n = 34`, `+8/+10/+13 pp`, and Empirical Intra-Task $\hat{\rho}$)

### A. Single-Repetition Exact Two-Sided McNemar Power ($R = 1$, $\alpha = 0.05$)
Generated programmatically in `build_consolidation_tables.py` -> `exposure_summary.json`:

| Stratum / Analysis Cut | Tasks (`n`) | `p10` | `p01` | Net Effect ($\Delta$) | Exact Two-Sided McNemar Power | Interpretation |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Unified `mechanism_applicable` (full)** | **`34`** | `0.35` | `0.02` | `+33 pp` | **`0.9309`** | Well-powered for a strong mechanism effect. |
| **Unified `mechanism_applicable` (full)** | **`34`** | `0.25` | `0.03` | `+22 pp` | **`0.6239`** | Moderate power; paired CI + mechanism telemetry required. |
| **Unified `mechanism_applicable` (full)** | **`34`** | `0.15` | `0.02` | **`+13 pp`** | **`0.2569`** | Underpowered (`p >= 0.05` is `INCONCLUSIVE`, not negative). |
| **Unified `mechanism_applicable` (full)** | **`34`** | `0.12` | `0.02` | **`+10 pp`** | **`0.1316`** | Underpowered (`p >= 0.05` is `INCONCLUSIVE`, not negative). |
| **Unified `mechanism_applicable` (full)** | **`34`** | `0.10` | `0.02` | **`+8 pp`** | **`0.0697`** | Underpowered (`p >= 0.05` is `INCONCLUSIVE`, not negative). |
| **`mechanism_applicable` independent of `e1card2`** | **`30`** | `0.35` | `0.02` | `+33 pp` | **`0.8855`** | Primary independent confirmation cut (`20` fresh + `10` eval non-`e1card2`). |
| **`mechanism_applicable` independent of `e1card2`** | **`30`** | `0.25` | `0.03` | `+22 pp` | **`0.5376`** | Moderate power on `e1card2`-independent tasks. |
| **`mechanism_applicable` independent of `e1card2`** | **`30`** | `0.15` / `0.12` / `0.10` | `0.02` | **`+13` / `+10` / `+8 pp`** | **`0.1893` / `0.0905` / `0.0455`** | Underpowered for modest effects. |
| **`os`-only sub-bucket** | **`21`** | `0.35` / `0.15` | `0.02` | `+33` / **`+13 pp`** | `0.6599` / `0.0605` | Tightest clause-matched sub-bucket. |
| **`mechanism_applicable` fresh/unexposed only** | **`20`** | `0.35` / `0.15` | `0.02` | `+33` / **`+13 pp`** | `0.6189` / `0.0500` | Reported separately; underpowered for `+13 pp`. |
| **`no_harm` screen** (detect `20%` harm) | `20` | `0.02` | `0.20` | `-18 pp` | `0.1469` | Monotone no-harm screen (stop threshold: `>= 3` regressions). |
| **E1 `mechanism_applicable` only** | **`5`** | `0.40` | `0.02` | `+38 pp` | **`0.0000`** | **Mathematically impossible** to reach `p < 0.05` on `n = 5` (`2 * 0.5^5 = 0.0625`). |
| **E1 full (`55` tasks, `1` rep)** | `55` | `0.15` / `0.12` / `0.10` / `0.05` | `0.02` / `0.02` / `0.02` / `0.01` | **`+13` / `+10` / `+8` / `+4 pp`** | **`0.5718` / `0.3729` / `0.2388` / `0.0353`** | Primary role is bounded paired CI + no-harm confirmation. |

### Pre-Registered Interpretation of Non-Significant Results (`p >= 0.05`) — Most Likely Outcome: `INCONCLUSIVE`
Because exact McNemar power for realistic net effects of `+8` to `+13 pp` is `0.05–0.06` on the **pre-registered primary `os` analysis (`n = 20–21`, $R=1$)** and `0.05–0.26` on `n = 30–34`, **the most likely frequentist outcome of Phase 1 is `INCONCLUSIVE` (`p >= 0.05`)**, which MUST NEVER be classified or reported as `NEGATIVE` ("no effect" or "proven ineffective"). In that event, the report delivers: (1) exact discordant counts `(b, c)`, $\hat{\Delta}$, and exact `95%` CIs for primary `os` (`n = 20` indep., `n = 21` full, `n = 14` fresh), secondary VLC (`n = 8`), negative control `active-tab` (`n = 5`, expected diff = `0`), and pooled `mechanism_applicable` (`n = 30` / `34`); (2) hierarchical Bayesian posteriors (`X10` downweighted $w_1=0.5$ + Phase 1 under skeptical prior $\mu \sim \mathcal{N}(0, 0.10^2)$, $\tau \sim \mathcal{N}^+(0, 0.10^2)$); (3) process measures (`gsettings`/`dconf` terminal usage, probe before `[INFEASIBLE]`); (4) `gpt1` weekly quota `%` consumed (from `quota_register.jsonl`), API-eq cost comparison, and calibrated false-`DONE` excess $\Delta_{\text{FD}}$; and (5) an explicit recommendation on whether to request new user approval for `no_harm` / `E1` or stop `e1card2`. Full frozen specification: `benchmarks/osworld/experiments/e1card2_mech_test/PROTOCOL_PHASE0_PHASE1.md`.

### B. Empirical Intra-Task Correlation $\hat{\rho}$ from Baseline (5 Reps/Task) and $R = 2$ Power Curves
Estimated via one-way random-effects ANOVA ICC(1) on frozen `pkgfix2` baseline `task.csv` (`slot_validi >= 2`, zero trajectory access; `exposure_summary.json -> empirical_baseline_icc_rho`):
- **All `358` multi-slot tasks (`1,788` slots)**: **$\hat{\rho} = 0.8189$** (`MSB = 0.8840`, `MSW = 0.0375`).
- **Non-E1 `303` tasks (`1,513` slots)**: **$\hat{\rho}_{\text{non-E1}} = 0.8158$**.
- **`mechanism_applicable` (non-E1, `41` tasks, `205` slots)**: **$\hat{\rho}_{\text{mech}} = 0.8662$** (`os`-only: `0.8517`).
- **`no_harm` (non-E1, `262` tasks, `1,308` slots)**: **$\hat{\rho}_{\text{noharm}} = 0.8002$**.

*Methodological note*: $\hat{\rho}$ is estimated on single-arm `A0` binary outcomes $Y_{i,r}^{A0}$ and serves as an empirical proxy for the within-task correlation of paired differences $d_{i,r} = Y_{i,r}^{\text{card}} - Y_{i,r}^{A0}$ ($\text{DEFF} = 1 + (R - 1)\rho$, $N_{\text{eff}} = (N \cdot R) / \text{DEFF}$, two-sided normal approximation, $\alpha = 0.05$):

| Design ($N$ tasks, $R=2$) | Effect ($\Delta$) | $\rho = 0.0$ ($N_{\text{eff}} = 2N$) | $\rho = 0.5$ ($\text{DEFF}=1.5$) | **Empirical $\hat{\rho}$** | $\rho = 1.0$ ($N_{\text{eff}} = N$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`mechanism_applicable` ($N=34$, $R=2$)** | `+22 pp` | `0.9648` | `0.8682` | **`0.7880`** ($\hat{\rho}=0.8662$, $N_{\text{eff}}=36.4$) | `0.7598` |
| **`mechanism_applicable` ($N=34$, $R=2$)** | **`+13 pp`** | `0.7822` | `0.6091` | **`0.5182`** ($\hat{\rho}=0.8662$, $N_{\text{eff}}=36.4$) | `0.4910` |
| **`mechanism_applicable` ($N=34$, $R=2$)** | **`+10 pp`** | `0.6282` | `0.4632` | **`0.3877`** ($\hat{\rho}=0.8662$, $N_{\text{eff}}=36.4$) | `0.3661` |
| **`mechanism_applicable` ($N=34$, $R=2$)** | **`+8 pp`** | `0.4990` | `0.3589` | **`0.2994`** ($\hat{\rho}=0.8662$, $N_{\text{eff}}=36.4$) | `0.2827` |
| **E1 full ($N=55$, $R=2$)** | **`+13 pp`** | `0.9363` | `0.8120` | **`0.7343`** ($\hat{\rho}=0.8158$, $N_{\text{eff}}=60.6$) | `0.6929` |
| **E1 full ($N=55$, $R=2$)** | **`+10 pp`** | `0.8287` | `0.6610` | **`0.5788`** ($\hat{\rho}=0.8158$, $N_{\text{eff}}=60.6$) | `0.5386` |
| **E1 full ($N=55$, $R=2$)** | **`+8 pp`** | `0.7018` | `0.5290` | **`0.4553`** ($\hat{\rho}=0.8158$, $N_{\text{eff}}=60.6$) | `0.4210` |
| **E1 full ($N=55$, $R=2$)** | `+4 pp` | `0.4115` | `0.2941` | **`0.2515`** ($\hat{\rho}=0.8158$, $N_{\text{eff}}=60.6$) | `0.2327` |

**Design implication**: At the empirical baseline correlation ($\hat{\rho}_{\text{mech}} = 0.8662$, $\hat{\rho}_{\text{non-E1}} = 0.8158$), a second repetition increases effective sample size by only **+7.2%** in `mechanism_applicable` ($34 \to 36.4$) and **+10.1%** on E1 ($55 \to 60.6$). Thus single-repetition coverage across unique tasks strictly dominates repeating fewer tasks.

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
| **1. Unified `mechanism_applicable` Test (Primary)** | All **`34` non-E1, non-design `mechanism_applicable` tasks**, `A0-pkgfix3` vs `e1card2`, `1` rep, **balanced arm order** (`17` AB / `17` BA stratified across fresh and eval-used), **mid-run integrity checkpoint after `17` pairs (`34` runs)**.<br>**Mandatory separate reporting**: (i) `20` fresh/unexposed, (ii) `14` eval-used split into `10` independent of `e1card2` vs `4` prior `e1card2`/`e1b2`-exposed (`12086550`, `8ba5ae7a`, `b6781586`, `e135df7c` — excluded from independent confirmation), (iii) `30` total independent of `e1card2`, (iv) sub-buckets (`21` `os`, `8` `base_setup`, `5` `active-tab`), (v) `34` full. | `68` (+6) | **`$95.9`** (`[$66.2, $133.1]`) | **`$145`** / **`$3.00`** | **Mid-run checkpoint (`17` pairs)**: abort on infra/harness defect or calibrated false-`DONE` rule below.<br>**Proceed to No-Harm/E1**: `>= 28/34` valid pairs (`>= 25/30` independent), `>= +3` net recoveries on the `30` `e1card2`-independent tasks (with positive signal in `20` fresh/unexposed), calibrated false-`DONE` rule passed, overhead `<= +15%`. **Stop**: `<= 0` net on the `30` independent tasks or calibrated false-`DONE` stop triggered. Non-significant positive result (`p >= 0.05`) is reported as **`INCONCLUSIVE`**, not negative. |
| **2. `no_harm` Stratum Screen** | **`20` fresh `no_harm` tasks** (`baseline_only`, stratified across apps), `A0-pkgfix3` vs `e1card2`, `1` rep, balanced order. | `40` (+4) | **`$53.8`** (`[$47.7, $59.9]`) | **`$75`** / **`$1.80`** | **Proceed to E1**: `>= 17/20` valid pairs, `<= 1` regression, overhead `<= +15%`. **Stop**: `>= 3` regressions. |
| **3. E1 Confirmation (`55` tasks)** | All **`55` `partially_exposed_E1`** tasks (`5` `mechanism_applicable`, `50` `no_harm`), `A0-pkgfix3` vs `e1card2`, `1` rep (`110` runs) or `2` reps (`220` runs, subject to $\rho$-adjusted power trade-off). | `110` (+8) [1 rep] or `220` (+15) [2 reps] | 1 rep: **`$148.5`** (`[$129.0, $169.3]`)<br>2 reps: **`$297.1`** (`[$257.9, $338.7]`) | 1 rep: **`$195`** / **`$4.50`**<br>2 reps: **`$385`** / **`$8.50`** | **Deliverables**: (1) paired per-task mean diff + 95% CI, (2) no-harm count on `50` `no_harm` E1 tasks, (3) stratified benchmark reweighted estimate (separate and combined), (4) complete-cost overhead. |
| **4. Lower-Priority Declared Arm: `A0-clean-H1`** | **Only the `23` tasks with historical tool-surface violations** (`A0-pkgfix3` vs `A0-clean-H1`, `1` rep). Executed **after** primary `e1card2` evaluation: `19` non-E1 tasks (`38` runs) first; the `4` E1 tasks (`869de13e`, `d68204bf`, `e8172110`, `f7dfbef3`, `8` runs) only if/when E1 opens. | `38` (+4) [non-E1] or `46` (+4) [all `23`] | Non-E1: **`$51.7`** (`[$43.1, $61.5]`)<br>All `23`: **`$62.5`** (`[$52.6, $73.5]`) | Non-E1: **`$70`** / **`$1.70`**<br>All `23`: **`$85`** / **`$2.00`** | **Success**: `>= 70%` reduction in tool-surface violations relative to paired `A0-pkgfix3` with `<= 1` regression and `<= +5%` cost overhead. |

### Historically Calibrated Stopping Rule on False `DONE` (Infeasible Tasks)
Empirical false-`DONE` rates on infeasible tasks (`exposure_summary.json -> false_done_stopping_calibration`):
- Frozen `pkgfix2` baseline (`A0`): **`3/90 = 3.33%`** on non-E1 infeasible tasks (`8/135 = 5.93%` across all `27` infeasible tasks; notably `4783cc41` alone had `2/5` false `DONE` under `A0`).
- `X4` (`A0` on `pkgfix3`): **`1/30 = 3.33%`**; `X5` (`e1card` v1 regression): **`3/30 = 10.00%`** (`+2` excess over `A0`); `X10` (`e1card2`): **`0/30 = 0.00%`**.
- On Phase 1's `3` infeasible tasks (`4783cc41`, `b3d4a89c`, `fe41f596`), observing `>= 1` false `DONE` occurs with probability `9.67%` even at the baseline `A0` rate (`3.33%`, or `16.75%` at `5.93%`), whereas `>= 2` excess false `DONE`s has binomial probability **`0.33%`** (`1.01%` at `5.93%`).

Therefore, the stopping rule uses **paired excess false `DONE`** $\Delta_{\text{FD}} = \text{FD}(e1card2) - \text{FD}(A0)$ (counting discordant regressions where `A0` outputs `[INFEASIBLE]` and `e1card2` outputs `DONE`):
1. **$\Delta_{\text{FD}} \le 0$**: Continue normally (concordant false `DONE` in both `A0` and `e1card2`, e.g. on `4783cc41`, is logged as baseline noise, not card-induced harm).
2. **$\Delta_{\text{FD}} = +1$ in Phase 1**: **PAUSE for trajectory audit** (not blind abort). Inspect the single discordant run: if the card's probe/workaround text induced an `X5`-style workaround -> **STOP `e1card2`**; if unrelated to card text -> log warning and continue.
3. **$\Delta_{\text{FD}} \ge +2$ in Phase 1** ($p = 0.0033$ under `3.33%` baseline rate) **or** cumulative `e1card2` false-`DONE` rate `> 10%` with $\Delta_{\text{FD}} \ge +2$ across Phases 1–3 (replicating `X5`'s `3/30` failure mode): **Immediate `STOP`**.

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
