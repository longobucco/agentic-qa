# Offline Analyses: H1 Robustness, Benchmark Reweighting, O1/O2 Status, and O3 Pilot Plan

**Date**: 2026-11-30  
**Scope**: Strictly offline synthesis (zero LLM/sandbox runs for O3; H1 no-harm 48-pair run launched separately).

---

## 1. H1 (`A0-clean-H1`) Robustness and Benchmark Reweighting
- **Observed H1 effect on the `19` non-E1 historical-violation tasks (`38/38` valid pairs)**:
  - Primary violation rate: **`13/38` (`34.21%`) -> `0/38` (`0.00%`)**, `-100.0%` relative reduction, exact two-sided sign-flip **`p = 0.0039`** (`SIGNIFICANT`).
  - Secondary pass rate: **`12/38` (`31.58%`) -> `20/38` (`52.63%`)**, `+21.05 pp` (task-clustered 95% CI `[+2.53, +39.57 pp]`, exact sign-flip `p = 0.0625`).
- **Robustness checks**:
  - Zero excess false `DONE` ($\Delta_{\text{FD}} = 0$); `0/78` `harness_dirty`; `78/78` Daytona sandboxes `ABSENT_DELETED`; `2/6` infra-only `429` relaunches (both resolved cleanly).
  - Crossover balance (`19` AB / `19` BA across Rep 1 and Rep 2) eliminates order/drift confounding.
  - Conversion consistency: `+8` net passes out of `13` prevented violations = **`61.5%`**, matching the historical `pkgfix2` non-violating pass rate on these tasks (`40/71 = 56.3%`).
- **Stratified Benchmark Reweighting (`N = 361` tasks)**:
  - Historical-violation stratum weight: $W_{\text{viol}} = 23 / 361 = 0.0637$; complementary non-violation stratum weight: $W_{\text{other}} = 338 / 361 = 0.9363$.
  - Contribution of the `23`-task stratum alone (assuming zero harm on the remaining `338` tasks, currently being tested by the `48`-task fresh no-harm run):
    $$\hat{\Delta}_{\text{bench}} = W_{\text{viol}} \cdot (+0.2105) + W_{\text{other}} \cdot \hat{\Delta}_{\text{noharm}} \approx +1.34\text{ pp} + 0.9363 \cdot \hat{\Delta}_{\text{noharm}}$$
  - With task-clustered $\text{SE}_{\text{viol}} = 0.0882$, the stratum contribution alone is **`+1.34 pp` (`95% CI [+0.16, +2.52 pp]`)**, which will be combined with the empirical $\hat{\Delta}_{\text{noharm}}$ and $\text{SE}_{\text{noharm}}$ once the `48`-pair fresh no-harm run completes.

---

## 2. Status of O1 and O2
- **O1 — Environment Capability Card (`e1card2`)**: **CLOSED (`INCONCLUSIVE`, generalizability outside `classF` not demonstrated)**.
  - Phase 1 (`34/34` valid pairs): Primary `os` independent (`n = 20`) yielded `+1/20` (`+5.0 pp`, `p = 1.0000`, primary Bayesian `w1 = 0.0` `P(mu > 0) = 0.5698`); fresh `os` (`n = 14`) yielded `0/14` discordant pairs; the single feasible recovery (`48d05431`) was caused by an `A0` tool-surface violation, not `gsettings`. No `no_harm` or `E1` runs authorized.
- **O2 — Protocol Hygiene (`A0-clean-H1`)**: **ACTIVE (Primary confirmed; No-Harm `48` pairs running)**.
  - Primary endpoint confirmed (`13/38 -> 0/38`, `p = 0.0039`).
  - Fresh `48`-pair no-harm screen (`h1_noharm_48`, `seed = 20261130`) currently executing on `gpt1` (`pkgfix3c`).
  - `E1` (`55` tasks) remains **untouched and unauthorized** pending no-harm results and explicit user approval before the **2026-12-11** experimental deadline.

---

## 3. O3 Pilot Plan (Offline Design Only — NOT Launched)
- **Trigger condition**: Consider O3 **only** if (a) H1 no-harm passes cleanly (`<= 2` net regressions, `<= +5%` cost overhead on non-violating tasks) AND (b) sufficient `gpt1` weekly quota and calendar time remain before **2026-12-11** (after the Dec 7 reset, leaving Dec 15–18 strictly for writing).
- **Candidate scope**: Any O3 candidate must NOT revisit abandoned mechanisms (`Spec-Anchor`, `RO-ACI`, `ARL v1`, `code`/`run_command`). The only remaining lightweight, evidence-backed hygiene addition is **`H1 + H2` (`DISPLAY=:99` factual note)**, or — if the user prefers confirmatory value over a new pilot — allocating the Dec 7–11 window directly to **confirmatory `E1` (`55` tasks, `1` rep = `110` runs, `~13–18%` of one `gpt1` weekly window) for `A0-clean-H1`**.
- **Pre-launch requirement**: Separate pre-registration, frozen hashes, and explicit user authorization required before any O3 or E1 run.
