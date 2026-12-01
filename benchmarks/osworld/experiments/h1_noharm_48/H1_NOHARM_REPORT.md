# `A0-clean-H1` No-Harm Screen Report (`48` Fresh Tasks × `1` Rep)

**Date**: 2026-12-01  
**Branch**: `exp/arl-offline-audit` (`harness_dirty: 0/101`)  
**Frozen protocol & amendments**: `protocol_h1_noharm_frozen.json`, `AMENDMENT_1_CONTAMINATION_RULE.md`, `AMENDMENT_2_429_AND_RELAUNCH_RULE.md` (both amendments were frozen mid-run **before reading any outcomes**, applied symmetrically to both arms).  
**Machine-readable summary**: `h1_noharm_results_summary.json`

---

## 1. Operational Compliance, Per-Arm Symmetry, and Protocol Amendments

- **Pairs completed & valid**: **`46/48`** (`101` episodes executed; `2` incomplete pairs excluded in full per Amendment 2 Rule 2 due to task-specific `EVAL_ERROR` on both attempt 1 and attempt 2: Pair `27` `efcf0d81` on `A0-pkgfix3` and Pair `37` `f3977615` on `A0-clean-H1`).
- **Per-arm operational breakdown**:
  - `A0-pkgfix3`: `50` episodes, `3` relaunches, `2` HTTP `429`s, mean `284.4 s` (median `186.4 s`).
  - `A0-clean-H1`: `51` episodes, `3` relaunches, `1` HTTP `429`, mean `254.5 s` (median `192.3 s`).
- **Integrity & cleanup**: `harness_dirty: 0/101`, `arm_hash_ok: 101/101`, `image_ok: 101/101`, **`101/101` Daytona sandboxes verified `ABSENT_DELETED`**, $\Delta_{\text{FD}} = 0$.
- **Contamination hits (`1/101` episodes)**:
  - Pair `6` (`236833a3`, `A0-pkgfix3`): lexical needle `"results"` inside arXiv abstract prose typed via `computer` `action: "type"` -> adjudicated `FALSE_POSITIVE_PROSE_IN_TYPE_AMENDMENT_1` (rule amended mid-run before reading outcomes).
- **`gpt1` weekly quota consumed** (`h1_noharm_quota_register.jsonl`): `+4%` before Nov 30 `15:52 CET` reset (`71% -> 75%`, stopped cleanly at `75%+3% > 77%`) + `+7%` after reset (`0% -> 7%`) = **`+11%` total** (`0.109%/run`), **`93%` residual** on the current Dec 7 window.
- **Active runtime**: **`7.55 hours`** (`mean = 269.3 s` = `4.49 min/run`).
- **API-eq complete-cost comparison (`46/46` pairs; comparison unit only)**: `A0-pkgfix3` `$36.167` vs. `A0-clean-H1` `$32.637` (**`-9.76%`**).

---

## 2. Pre-Registered No-Harm Results (`46/46` Valid Pairs)

| Endpoint | `A0-pkgfix3` | `A0-clean-H1` | Discordant `(b / c)` | Net ($\hat{\Delta}$) | 95% CI | Exact McNemar `p` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **PRIMARY: No-harm pass rate (`n = 46`)** | `38/46` (`82.61%`) | `39/46` (`84.78%`) | **`1` rec / `0` reg** | **`+1` (`+2.17 pp`)** | `[-2.04, +6.39 pp]` | `1.0000` |
| **Sensitivity: No-relaunch pairs (`n = 42`)** *(selection-bias risk toward shorter episodes)* | — | — | **`1` rec / `0` reg** | **`+1` (`+2.38 pp`)** | — | `1.0000` |
| **SECONDARY: Tool-surface violations (`n = 46`)** | `0/46` (`0.0%`) | `0/46` (`0.0%`) | `0 / 0` | `0` (`0.0 pp`) | — | `1.0000` |

---

## 3. Conclusion
`A0-clean-H1` passed the `48`-task fresh no-harm screen with **`0` regressions**, **`0` induced violations**, **`0` excess false `DONE`s**, and **`-9.76%` API-eq cost delta**. Combined with the `19`-task historical-violation result (`13/38 -> 0/38` violations, `p = 0.0039`; `+21.05 pp` pass rate), `A0-clean-H1` is **cleanly eligible for confirmatory `E1` (`55` tasks)** pending explicit user authorization before the **2026-12-11** experimental deadline (`93%` weekly `gpt1` quota residual currently available).
