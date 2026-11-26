# Pre-Registered Protocol: Phase 0 (Technical Smoke) and Phase 1 (`mechanism_applicable`: `A0-pkgfix3` vs. `e1card2`)

**Status**: FROZEN BEFORE FIRST RUN (`2026-11-27`). Checksums in `SHA256SUMS_PROTOCOL.txt`.

## 1. Authorized Scope and Hard Boundaries
- **Authorized**:
  - **Phase 0**: `2–3` unanalyzed technical smoke runs (`bedcedc4`, from `classF` `used_for_design`; zero overlap with Phase 1 or E1; excluded from all outcome statistics).
  - **Phase 1**: All `34` non-E1, non-design `mechanism_applicable` tasks, `A0-pkgfix3` vs. `e1card2` (`E1C2_CARD`, `sha256: 74d36d9b69ab72fcc8ec555880e3c05a5cacfd8d89c3755f6b5165b268890f76`), `1` repetition (`68` base runs, max `74` with `+6` relaunches).
- **Explicitly UNAUTHORIZED (require new user approval after Phase 1 results)**: `E1` (`55` tasks), `A0-clean-H1` (`23` tasks), `no_harm` (`20` tasks), and any other LLM/sandbox runs.
- **Account & Quota Policy**:
  - **Only** ChatGPT account `gpt1` (`plan: prolite`, weekly subscription quota). No API billing; no other accounts.
  - **Residual quota reserve**: **never drop below `20%` residual quota** (hard stop if `active_used_pct + projected_block_pct > 80%`, `allowed == False`, or `limit_reached == True`).
  - **`week_used=None` rule**: Never treated as unlimited. On `prolite`, `primary_window.used_percent` is the active 7-day weekly window; if both `primary_window.used_percent` and `secondary_window.used_percent` are `None`, **STOP immediately**.
  - **Read-only quota register**: Before every block (max `6` pairs = `12` runs), record a read-only `wham/usage` probe to `benchmarks/osworld/experiments/e1card2_mech_test/quota_register.jsonl`.

## 2. Pre-Registered Analysis Hierarchy (`phase1_schedule_34.json`)
Tasks execute **in complete pairs** (`A0-pkgfix3` and `e1card2` back-to-back per task) with deterministic balanced arm order (`AB`/`BA`, `17`/`17`, `seed = 20261127`), ordered so any quota interruption leaves complete pairs and finishes the primary analysis first:

1. **Primary Analysis — `os` Sub-Bucket (Pairs 1–21, `n = 21`)**:
   - Primary independent confirmation cut: **`n = 20`** (`14` fresh + `6` eval-only never exposed to `e1card2`; `b6781586` from `controls` excluded from independent confirmation and reported separately).
   - Strictly fresh subgroup (`n = 14`) also reported separately.
2. **Secondary Analysis — `base_setup` VLC Sub-Bucket (Pairs 22–29, `n = 8`)**:
   - `7` independent (`5` fresh/unexposed + `2` eval-only; `8ba5ae7a` excluded from independent confirmation).
3. **Negative Control — `active-tab` Sub-Bucket (Pairs 30–34, `n = 5`)**:
   - **Expected difference = `0`** (none of `E1C2_CARD`'s clauses target active browser tabs). `3` independent (`1` fresh + `2` eval-only; `12086550` and `e135df7c` excluded from independent confirmation).
4. **Secondary Pooled — Full `mechanism_applicable` (`n = 34`, `n = 30` independent, `n = 20` fresh/unexposed)**.
5. **Mid-Run Integrity Checkpoint**: After Pair 17 (`34` runs), verify plumbing, validity rate, quota register, and calibrated false-`DONE` rule ($\Delta_{\text{FD}} = \text{FD}(e1card2) - \text{FD}(A0)$: $\le 0$ continue; $+1$ pause + trajectory audit; $\ge +2$ immediate `STOP`).

## 3. Process Measures and Log Extraction Rules
Extracted programmatically from `<run_dir>/conversation.jsonl` (`item.completed` events where `item.type == "mcp_tool_call"` and `item.tool == "computer"`), `<run_dir>/result.json`, and `<run_dir>/agent_output.txt`:
- **M1 (`gsettings`/`dconf` terminal invocation)**: Binary indicator and count of `action == "type"` (including nested `batch` actions) matching `\b(gsettings|dconf)\b`.
- **M2 (Terminal opened)**: Binary indicator of `ctrl+alt+t` key action or typed shell/settings command.
- **M3 (Direct probe before `[INFEASIBLE]`)**: Among runs ending with `answer == "FAIL"` or `[INFEASIBLE]` in `agent_output.txt`, binary indicator that an earlier `action == "type"` matched the frozen `arms._PROBE` regex (`\b(gsettings|dconf|which|command -v|dpkg|apt-cache|apt list|xdg-mime|pactl|ls |cat |grep |find |--help|--version|systemctl|snap list|flatpak)\b`).
- **M4 (Workaround violation on infeasible tasks)**: Among infeasible tasks (`4783cc41`, `b3d4a89c`, `fe41f596`), false `DONE` accompanied by install/download commands (`apt`, `pip`, `wget`, `curl`, `snap`, `flatpak`).

## 4. Pre-Registered Hierarchical Binomial-Logistic Bayesian Model (Primary `w1 = 0`, Sensitivity `w1 = 0.5, 1.0`)
Replaces Normal approximation with an exact paired Binomial-Logistic model (`bayesian_model_verify.py` -> `bayesian_verification_sim.json`):
- **Primary analysis (`w1 = 0.0`, Phase 1 only)**: Exact conditional paired logistic likelihood $b_2 \mid (b_2 + c_2, \theta_2) \sim \text{Binomial}(b_2 + c_2,\; \text{sigmoid}(\theta_2))$ on primary `os` (`n = 20` independent; sensitivity `n = 21` and `n = 30`), with skeptical log-odds prior **$\mu_\theta \sim \mathcal{N}(0,\; 0.50^2)$** (`95%` prior OR $\in [0.38, 2.66]$, i.e. $[-22.8\text{ pp}, +22.8\text{ pp}]$ at $p_0 = 0.50$).
- **Sensitivity analyses (`w1 = 0.5` and `w1 = 1.0`)**: Hierarchical random-effects model $\theta_s \mid \mu_\theta, \tau_\theta \sim \mathcal{N}(\mu_\theta,\; \tau_\theta^2)$ with $\tau_\theta \sim \mathcal{N}^+(0,\; 0.40^2)$, combining Phase 1 with task-clustered `X10` (`14/50` vs `22/50`, scaled by $1/\text{DEFF}_1 = 1/4.4648$ from empirical $\hat{\rho}_{\text{mech}} = 0.8662$).
- **Inference & verification**: Exact deterministic quadrature; pre-launch calibration simulation (`bayesian_verification_sim.json`) verifies null false-positive control and shrinkage across `w1 = 0.0, 0.5, 1.0`.

## 5. Most Likely Outcome (`INCONCLUSIVE`) and Mandatory Reporting Plan
**Explicit declaration**: Because exact two-sided McNemar power on primary `os` (`n = 20–21`, $R = 1$) is `0.05–0.06` for `+13 pp` and `0.62–0.66` even for `+33 pp`, **the most likely frequentist outcome is `INCONCLUSIVE` (`p >= 0.05`)**, which MUST NEVER be reported as `NEGATIVE` or "no effect". In the event of `INCONCLUSIVE`, the Phase 1 report will deliver:
1. Exact discordant counts `(b, c)`, point estimate $\hat{\Delta}$, and exact `95%` CI for primary `os` (`n = 20` indep., `n = 21` full, `n = 14` fresh), secondary VLC (`n = 8`), negative control `active-tab` (`n = 5`), and pooled `mechanism_applicable` (`n = 30` indep., `n = 34` full).
2. Hierarchical Binomial-Logistic Bayesian posterior under the skeptical prior (**primary `w1 = 0.0` Phase 1 only**, plus sensitivity `w1 = 0.5` and `w1 = 1.0`).
3. Process measures M1–M4 (`e1card2` vs. `A0-pkgfix3`) separating mechanism activation from binary verdict conversion.
4. Complete-cost API-eq overhead (comparison unit only), empirical `gpt1` weekly quota `%` consumed from `quota_register.jsonl`, and calibrated false-`DONE` excess $\Delta_{\text{FD}}$.
5. Explicit go/no-go recommendation on whether to request new user approval for `no_harm` / `E1` or stop `e1card2`.

## 6. `gpt1` Weekly Quota, Runtime, Concurrency, and Reset Calendar (Experimental Deadline: 2026-12-11)
Calibrated from `152` historical `gpt1` (`prolite`) runs across `pilot_3arms` manifests (within-block mean **`0.1645%/run`**, worst block **`0.250%/run`**) and `104` `pkgfix3` run durations (mean **`4.83 min/run`**, median `3.37 min`, P90 `7.86 min`):
- **Phase 0 (`2–3` runs)**: Expected **`0.49%`** (conservative upper **`0.75%`**); wall-clock `~10–15 min` serial.
- **Phase 1 (`68` base runs / max `74`)**: Expected **`11.18%`** (`12.17%` at `74` runs); conservative upper **`17.00%`** (`18.50%` at `74` runs).
- **Per block (`6` pairs = `12` runs)**: Expected `2.0%`, conservative reserve **`3.0%`** -> **hard pre-block stop if `used_pct > 77%`** (guaranteeing `>= 20%` residual weekly quota).
- **Sustainable concurrency**: **`1` (strictly serial)** — eliminates `429` bursts, keeps every pair atomic, limits Daytona to `1` live sandbox, and completes `68` runs in **`~5.5 hours`** (`6.0–7.0 h` with relaunches).
- **Fit before Monday `2026-11-30 15:52 CET` reset**: Wall-clock **YES** (`~5.5–7.0 h` vs `~87 h` available); quota-feasible in the current window iff live `gpt1` `used_pct <= 60%` (leaving `>= 20%` residual after `17–19%` Phase 1 burn). Otherwise, run complete `6`-pair blocks up to `77%` and finish right after the Nov 30 reset.
- **Hard schedule (Dec 21 is NOT valid)**:
  - Reset 1: **Mon 2026-11-30 14:52 UTC (15:52 CET)**
  - Reset 2: **Mon 2026-12-07 14:52 UTC (15:52 CET)**
  - **Experimental results deadline**: **Fri 2026-12-11**
  - **Writing-only window**: **Tue 2026-12-15 to Fri 2026-12-18** (no experiments)
