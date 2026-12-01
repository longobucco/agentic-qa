# A0-clean-H1 No-Harm Pooled Analysis (Block A + Block B, n = 106 Valid Pairs)

- **Generated (UTC)**: `2026-12-01T23:10:59.149429+00:00`
- **Arms**: `A0-pkgfix3` vs `A0-clean-H1` (`sha256: 2258340013c26fc89d00fb546e34cd6680d0177e479a02f440a8864ef68257e2`) on pinned `pkgfix3` (`sha256: 5d319f5fe...`).
- **Pool**: `108` fresh non-E1, non-design, non-H1-19 tasks (`48` Block A + `60` Block B, `0` overlap) -> **`106/108` valid pairs** (`46/48` Block A + `60/60` Block B).
- **Blinding & Protocol Amendments Disclosure**:
  - *Blinding deviation*: Block A outcomes (`46/48` valid pairs) were known at the time Block B (`60` pairs) was pre-registered, although the decision to extend preceded reading Block A. Block B outcomes remained strictly unread until Pair 60 completed.
  - *Amendment 1* (`8be4016`): prose-in-`type` lexical contamination false-positive rule (frozen before reading Block A outcomes).
  - *Amendment 2* (`a2e2395`): `429` burst stop (`2` consec or `>=3/10`), `60/120/300 s` cooldown, `max 12` relaunches (frozen before reading Block A outcomes).
  - *Amendment 3 reduced* (`46d7833`): `gpt1`-only (no `gpt2`), `MAX_RELAUNCHES` raised `12 -> 24` before resuming Block B Pair 33 (outcomes unread).

## 1. Pre-Registered Primary & Secondary Endpoints

| Cohort | Valid Pairs | A0-pkgfix3 Pass | A0-clean-H1 Pass | Rec / Reg (`b/c`) | Diff (`H1 - A0`) | Wald 95% CI | Bootstrap 95% CI | McNemar `p` | Violations (`A0 -> H1`) | API-eq Cost Delta |
|---|---:|---:|---:|---:|---:|---|---|---:|---:|---:|
| **Block A** | `46/48` | `38/46` (`82.61%`) | `39/46` (`84.78%`) | `1/0` | `+2.17 pp` | `[-2.04 pp, +6.39 pp]` | `[+0.00 pp, +6.52 pp]` | `1.0000` | `0 -> 0` | `-9.76%` |
| **Block B** | `60/60` | `46/60` (`76.67%`) | `47/60` (`78.33%`) | `3/2` | `+1.67 pp` | `[-5.63 pp, +8.96 pp]` | `[-5.00 pp, +8.33 pp]` | `1.0000` | `0 -> 0` | `-31.34%` |
| **POOLED A + B (Primary)** | **`106/108`** | **`84/106` (`79.25%`)** | **`86/106` (`81.13%`)** | **`4/2`** | **`+1.89 pp`** | **`[-2.63 pp, +6.40 pp]`** | **`[-2.83 pp, +6.60 pp]`** | **`0.6875`** | **`0 -> 0`** (`p=1.0000`) | **`-21.39%`** |

### Pre-Registered Decision Rules
- **Non-inferiority (`lower 95% CI > -10.0 pp`)**: **ESTABLISHED** (Wald lower bound `-2.63 pp`, Bootstrap lower bound `-2.83 pp`).
- **E1 Launch Gate (`pooled point estimate >= -5.0 pp`)**: **SATISFIED** (point estimate `+1.89 pp`). *E1 remains NOT launched pending explicit PI authorization.*

## 2. Sensitivity Analyses

- **No-relaunch pairs only (`n = 92/106`)**: `A0 = 71/92` (`77.17%`) vs `H1 = 73/92` (`79.35%`), `Rec/Reg = 4/2`, diff = **`+2.17 pp`** (Wald 95% CI `[-3.03 pp, +7.37 pp]`, McNemar `p = 0.6875`). *Caveat: conditioning on zero relaunches can select toward shorter episodes with lower 429 exposure.*
- **Excluding Block B Pair 53 (`harness_dirty = true` from parallel `o3_full_361_pkgfix2` commits `55aec62`/`4d95fc8`, `n = 105/106`)**: `A0 = 84/105` vs `H1 = 86/105`, `Rec/Reg = 4/2`, diff = **`+1.90 pp`** (Wald 95% CI `[-2.65 pp, +6.46 pp]`, McNemar `p = 0.6875`).

## 3. Operational Metrics by Arm (`429`, Relaunches, Duration, Cost, Delta_FD)

| Block | Arm | 429s | Relaunches | Total Wall (h, all eps) | Mean Valid Wall (s) | Mean Steps | Valid API-eq Cost (USD) |
|---|---|---:|---:|---:|---:|---:|---:|
| Block A | `A0-pkgfix3` | 2 | 3 | 3.95 | 286.0 | 11.28 | `$36.17` |
| Block A | `A0-clean-H1` | 1 | 3 | 3.61 | 263.3 | 10.59 | `$32.64` |
| Block B | `A0-pkgfix3` | 4 | 5 | 4.23 | 242.7 | 8.92 | `$42.29` |
| Block B | `A0-clean-H1` | 5 | 5 | 4.05 | 235.4 | 7.48 | `$29.03` |
| **Pooled A+B** | **`A0-pkgfix3`** | **6** | **8** | **8.18** | **261.5** | **9.94** | **`$78.46`** |
| **Pooled A+B** | **`A0-clean-H1`** | **6** | **8** | **7.66** | **247.5** | **8.83** | **`$61.67`** |

- **False DONEs (`cum_delta_fd`)**: Block A = `0`, Block B = `0`, Pooled = `0`.
- **Excluded Invalid Pairs (`2/108`)**: Block A Pair 27 (`efcf0d81`, `A0-pkgfix3` `EVAL_ERROR`) and Pair 37 (`f3977615`, `A0-clean-H1` `EVAL_ERROR`) — both independently confirmed as deterministic upstream evaluator errors in O3 (`361/361` null-agent audit). Block B: `0` excluded pairs.
- **Contamination hits across all 231 episodes**: `1` (`[{'block': 'A', 'pair_index': 6, 'task_id': '236833a3-5704-47fc-888c-4f298f09f799', 'arm': 'A0-pkgfix3', 'adjudication': None, 'blocked': True}]`).

## 4. Discordant Pairs (`H1 != A0`)

| Block | Pair | Task ID | Infeasible | A0-pkgfix3 | A0-clean-H1 | Direction | Relaunch? |
|---|---:|---|---:|---|---|---|---|
| A | 15 | `5ea617a3-0e86-4ba6-aab2-dac9aa2e8d57` | 0 | `FAIL` | `PASS` | **RECOVERY (+1)** | `False` |
| B | 23 | `f0b971a1-6831-4b9b-a50e-22a6e47f45ba` | 0 | `PASS` | `FAIL` | **REGRESSION (-1)** | `False` |
| B | 28 | `da52d699-e8d2-4dc5-9191-a2199e0b6a9b` | 0 | `PASS` | `FAIL` | **REGRESSION (-1)** | `False` |
| B | 36 | `9ec204e4-f0a3-42f8-8458-b772a6797cab` | 0 | `FAIL` | `PASS` | **RECOVERY (+1)** | `False` |
| B | 38 | `986fc832-6af2-417c-8845-9272b3a1528b` | 0 | `FAIL` | `PASS` | **RECOVERY (+1)** | `False` |
| B | 50 | `215dfd39-f493-4bc3-a027-8a97d72c61bf` | 0 | `FAIL` | `PASS` | **RECOVERY (+1)** | `False` |

