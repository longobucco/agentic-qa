# O1: Paired Contrast — Phase 1 (`astra-old`) vs. Frozen Replication (`pkgfix2`) on `46` Common Tasks

**Sources**: `benchmarks/osworld/campaign_analysis/tables/task_matrix.csv` (`astra-old_pass/valid`) and `docs/campaign_analysis/dossier_neon_20261124/dati/task.csv` (`pkgfix2` frozen replication); machine-readable output in `o1_o2_computed.json`.

## Summary Results (`N = 46` Common Tasks)

| Metric | Phase 1 (`astra-old`) | Frozen Replication (`pkgfix2`) | Paired Difference (`Rep - Phase 1`) |
| :--- | :---: | :---: | :---: |
| **Micro pass rate (valid runs)** | `54/132` (`40.91%`) | `163/228` (`71.49%`) | `+30.58 pp` (micro) |
| **Task-level mean pass rate** | **`41.30%`** | **`71.74%`** | **`+30.43 pp`** |
| **95% Task-Clustered Bootstrap CI** (`10,000` resamples, `seed = 20261201`) | — | — | **`[+14.35 pp, +46.09 pp]`** |
| **Task-level direction (`46` tasks)** | — | — | **`17` improved / `4` regressed / `25` tied** |

## Interpretation
On the exact `46` tasks evaluated in both Phase 1 (`54/132` valid runs) and the frozen `pkgfix2` replication (`163/228` valid runs), the task-clustered paired contrast is **`+30.43 pp` (`95%` bootstrap CI `[+14.35, +46.09 pp]`)**, confirming a large, statistically robust infrastructure/protocol effect separating the Phase 1 environment from the official pinned replication (not a model weight change).
