# Pre-Registered Experiment Report: `A0-clean-H1` vs. `A0-pkgfix3` (`19` Non-E1 Historical Violation Tasks × `2` Reps)

**Date**: 2026-11-30  
**Branch**: `exp/arl-offline-audit` (launch commit `230b3ec`, `harness_dirty: false` on all 78 episodes)  
**Protocol**: `protocol_h1_frozen.json` & `analyze_h1_results.py` (all 7 frozen hashes verified `OK` in `SHA256SUMS_H1_PROTOCOL.txt`)  
**Machine-readable summary**: `h1_results_summary.json`

---

## 1. Operational Compliance, Quota, Duration, and Integrity

| Metric | Observed Value | Pre-Registered Rule / Target |
| :--- | :--- | :--- |
| **Complete & valid pairs** | **`38/38`** (`19` non-E1 tasks × `2` reps; `0` E1 overlap) | `38` exact `AB`/`BA` crossover pairs |
| **Total episodes executed** | `78` (`76` base + `2` relaunches) | Max `82` (`+6` relaunches) |
| **Relaunches used** | **`2/6`** (non-consecutive `429` infra invalidities in Pairs 1–19; `0` in Pairs 20–38) | Infrastructure invalidity only; max `6` |
| **HTTP `429` errors** | **`2`** (non-consecutive; stop threshold `2` consecutive or `>= 3` total not triggered) | Stop on `2` consecutive or `>= 3` total |
| **Harness & provenance integrity** | `harness_dirty: 0/78`, `arm_hash_ok: 78/78`, `image_ok: 78/78` | `100%` match to frozen `A0_CLEAN_H1_CARD` & `pkgfix3` digest |
| **Daytona sandbox cleanup** | **`78/78` verified `ABSENT_DELETED`** (`0` live) | Every sandbox verified deleted post-run |
| **Blinded Pair-19 checkpoint** | Passed (`19/19` valid, `2/6` relaunches, `2` `429`s, $\Delta_{\text{FD}} = 0$, quota `64%`) | Infra, quota, sandboxes, and $\Delta_{\text{FD}}$ only |
| **Calibrated false-`DONE` rule ($\Delta_{\text{FD}}$)** | **`0`** | Pause at `+1`, immediate stop at `>= +2` |
| **`gpt1` weekly quota consumed** | **`58%` -> `71%` (`+13%` total; `0.167%/run`)**; **`29%` residual** | Stop if `used_pct > 77%` (min `20%` residual); logged in `h1_quota_register.jsonl` |
| **Active runtime** | **`10.12 hours`** active (`mean = 467.3 s` = `7.79 min/run`, `median = 256.8 s` = `4.28 min/run`; `68.1 h` total span includes user-requested pause between Pairs 29 and 30) | Serial (`concurrency = 1`) |
| **API-eq complete-cost comparison** (`38/38` pairs; comparison unit only) | `A0-pkgfix3`: `$41.074` vs. `A0-clean-H1`: `$53.703` (**`+30.75%`**; reflects `A0` aborting early on `13` violating runs while `H1` completed full compliant trajectories) | Logged for transparency |

---

## 2. Pre-Registered Endpoint Results (`38/38` Valid Pairs, `N = 19` Tasks)

| Endpoint | `A0-pkgfix3` | `A0-clean-H1` | Mean Paired Diff (`H1 - A0`) | Task-Clustered 95% CI | Relative Change | Exact Sign-Flip `p` (Two-Sided) | Classification |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **PRIMARY: Tool-surface violation rate per run** | **`13/38` (`34.21%`)** | **`0/38` (`0.00%`)** | **`-34.21 pp`** (`SE = 9.41 pp`) | **`[-53.97, -14.45 pp]`** | **`-100.0%`** | **`0.0039`** | **`SIGNIFICANT`** (exceeds `>= 70%` target) |
| **SECONDARY: Official pass rate (`SUCCESS`)** | **`12/38` (`31.58%`)** | **`20/38` (`52.63%`)** | **`+21.05 pp`** (`SE = 8.82 pp`) | **`[+2.53, +39.57 pp]`** | **`+66.67%`** | **`0.0625`** | **`INCONCLUSIVE`** (per strict `p < 0.05` rule; CI strictly `> 0`) |

---

## 3. Scientific Interpretation
- **Primary hypothesis confirmed**: Adding the 3-sentence protocol-hygiene contract (`A0_CLEAN_H1_CARD`, zero evaluator/gold hints, zero new tools) **completely eliminated tool-surface violations** (`13/38 -> 0/38`, `-100.0%`, `p = 0.0039`) on the targeted historical-violation tasks with `0` excess false `DONE`s ($\Delta_{\text{FD}} = 0$).
- **Secondary pass-rate signal**: Preventing violations lifted paired pass rate from `31.58%` (`12/38`) to `52.63%` (`20/38`, `+21.05 pp`, task-clustered 95% CI `[+2.53, +39.57 pp]`). Under the strict pre-registered two-sided exact sign-flip test (`p = 0.0625`), the secondary endpoint is formally reported as `INCONCLUSIVE` at $\alpha = 0.05$, while the direction and magnitude (`+8` net passes out of `13` prevented violations = `61.5%` conversion) closely match the historical non-violating pass rate (`56.3%`).
- **Cost & runtime trade-off**: Compliant `A0-clean-H1` runs consumed `+30.75%` more API-eq tokens than `A0-pkgfix3` on these `19` tasks because `A0` terminated early on its `13` violating runs; on non-violating tasks, the 3-sentence addendum carries negligible overhead.
