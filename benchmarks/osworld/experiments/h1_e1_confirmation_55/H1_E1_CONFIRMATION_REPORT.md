# A0-clean-H1 Confirmatory E1 Report (Separate from Pooled A+B No-Harm)

- **Generated (UTC)**: `2026-12-03T00:47:31.679218+00:00`
- **Scope**: Separate confirmatory evaluation on the `55`-task E1 split (`h1_e1_confirmation_55`, `0f2dd5d` isolated worktree). Primary non-inferiority remains the pooled A+B analysis (`n = 106/108`).
- **Integrity**: `harness_dirty = 0/115`, `cum_delta_fd = 0`, weekly `gpt1` reset window `2026-12-09 05:45 CET`.

## 1. Primary & Sensitivity Results (With and Without Pair 28)

| Cohort | Valid Pairs | A0-pkgfix3 | A0-clean-H1 | Rec/Reg (`b/c`) | Diff (`H1 - A0`) | Wald 95% CI | Bootstrap 95% CI | McNemar `p` | Violations (`A0 -> H1`) | API-eq Cost Delta |
|---|---:|---:|---:|---:|---:|---|---|---:|---:|---:|
| **E1 Full (incl. Pair 28)** | `55/55` | `38/55` (`69.09%`) | `39/55` (`70.91%`) | `2/1` | **`+1.82 pp`** | `[-4.34 pp, +7.97 pp]` | `[-3.64 pp, +7.27 pp]` | `1.0000` | `3 -> 1` (`p=0.5000`) | `-4.68%` |
| **E1 Excl. Pair 28** | `54/54` | `38/54` (`70.37%`) | `39/54` (`72.22%`) | `2/1` | **`+1.85 pp`** | `[-4.42 pp, +8.12 pp]` | `[-3.70 pp, +7.41 pp]` | `1.0000` | `3 -> 1` | `-4.10%` |
| **No-Relaunch Pairs Only** | `50/55` | `33/50` (`66.00%`) | `34/50` (`68.00%`) | `2/1` | `+2.00 pp` | `[-4.77 pp, +8.77 pp]` | `[-4.00 pp, +8.00 pp]` | `1.0000` | `3 -> 1` | `-3.75%` |

*Caveat on no-relaunch sensitivity: excluding relaunched pairs can select toward shorter episodes with lower 429 exposure.*

## 2. Operational Metrics by Arm

| Arm | 429s | Relaunches | Total Wall (h, all eps) | Mean Valid Wall (s) | Mean Steps | Valid API-eq Cost (USD) |
|---|---:|---:|---:|---:|---:|---:|
| `A0-pkgfix3` | 3 | 3 | 5.99 | 387.4 | 17.93 | `$79.60` |
| `A0-clean-H1` | 0 | 2 | 6.44 | 402.8 | 17.33 | `$75.88` |

- **Excluded Invalid Pairs**: `0` (`[]`).
- **Lexical Contamination Hits Logged**: `6` (`[{'pair_index': 28, 'task_id': '3e3fc409-bff3-4905-bf16-c968eee3f807', 'arm': 'A0-clean-H1', 'adjudication': 'BLOCKED_NON_TYPE_ACTION'}, {'pair_index': 28, 'task_id': '3e3fc409-bff3-4905-bf16-c968eee3f807', 'arm': 'A0-pkgfix3', 'adjudication': 'BLOCKED_NON_TYPE_ACTION'}, {'pair_index': 44, 'task_id': '2c1ebcd7-9c6d-4c9a-afad-900e381ecd5e', 'arm': 'A0-clean-H1', 'adjudication': 'CLEAN_OR_BASE_EXEMPT'}, {'pair_index': 44, 'task_id': '2c1ebcd7-9c6d-4c9a-afad-900e381ecd5e', 'arm': 'A0-pkgfix3', 'adjudication': 'CLEAN_OR_BASE_EXEMPT'}, {'pair_index': 48, 'task_id': '5bc63fb9-276a-4439-a7c1-9dc76401737f', 'arm': 'A0-clean-H1', 'adjudication': 'CLEAN_OR_BASE_EXEMPT'}, {'pair_index': 48, 'task_id': '5bc63fb9-276a-4439-a7c1-9dc76401737f', 'arm': 'A0-pkgfix3', 'adjudication': 'CLEAN_OR_BASE_EXEMPT'}]`).

## 3. Discordant Pairs (`H1 != A0`)

| Pair | Task ID | Infeasible | A0-pkgfix3 | A0-clean-H1 | Direction | Relaunch? |
|---:|---|---:|---|---|---|---|
| 1 | `a097acff-6266-4291-9fbd-137af7ecd439` | 0 | `FAIL` | `PASS` | **RECOVERY (+1)** | `False` |
| 51 | `788b3701-3ec9-4b67-b679-418bfa726c22` | 0 | `PASS` | `FAIL` | **REGRESSION (-1)** | `False` |
| 53 | `f7dfbef3-7697-431c-883a-db8583a4e4f9` | 0 | `FAIL` | `PASS` | **RECOVERY (+1)** | `False` |

