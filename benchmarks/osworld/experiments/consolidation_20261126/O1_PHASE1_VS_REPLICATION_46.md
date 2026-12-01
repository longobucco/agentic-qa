# O1: Paired Contrast — Phase 1 (`astra-old`) vs. Frozen Replication (`pkgfix2`) on `46` Common Tasks

**Sources**: `benchmarks/osworld/campaign_analysis/tables/task_matrix.csv` (`astra-old_pass/valid`), `benchmarks/osworld/campaign_analysis/{METHODOLOGY.md, FINDINGS.md}`, and `docs/campaign_analysis/dossier_neon_20261124/dati/task.csv` (`pkgfix2` frozen replication); machine-readable output in `o1_o2_computed.json`.

## 1. Selection Provenance of the `46` Phase 1 Tasks
- Phase 1 (`astra-old`, closed-book) executed `53` tasks (`157` runs) as a partial chronological run before the Phase 1 infrastructure was retired in favor of the pinned official replication.
- After excluding `17` CLI-aborted / rate-limited runs (`FINDINGS.md`, L12 & L35), `7` tasks had zero valid runs remaining, leaving **`46` tasks with `>= 1` valid run (`132` valid runs: `54/132 = 40.91%`)**.
- **Outcome independence**: Task inclusion in the `46`-task set was **not** conditioned on task pass/fail outcomes (it reflects chronological coverage before Phase 1 termination minus `7` fully aborted tasks), though it is a non-random convenience subset of the `361`-task benchmark and cannot be extrapolated as an unbiased population estimate.

## 2. Paired Contrast (`N = 46` Common Tasks)

| Metric | Phase 1 (`astra-old`) | Frozen Replication (`pkgfix2`) | Paired Difference (`Rep - Phase 1`) |
| :--- | :---: | :---: | :---: |
| **Micro pass rate (valid runs)** | `54/132` (`40.91%`) | `163/228` (`71.49%`) | `+30.58 pp` (micro) |
| **Task-level mean pass rate** | **`41.30%`** | **`71.74%`** | **`+30.43 pp`** |
| **95% Task-Clustered Bootstrap CI** (`10,000` resamples, `seed = 20261201`) | — | — | **`[+14.35 pp, +46.09 pp]`** |
| **Task-level direction (`46` tasks)** | — | — | **`17` improved / `4` regressed / `25` tied** |

## 3. Interpretation (Combined Protocol + Infrastructure Difference)
The observed **`+30.43 pp` (`95%` bootstrap CI `[+14.35, +46.09 pp]`)** contrast reflects a **combined protocol and infrastructure difference**, **not** the isolated effect of any single factor. Phase 1 (`astra-old`) and the frozen replication (`pkgfix2`) differed simultaneously in:
1. **Guest VM stability / rendering** (`53.7%` black-desktop failures in `astra-old` vs. `13.5%` in `astra-new`);
2. **Action/tool surface** (Phase 1 tools including `run_python` vs. official `computer`-only MCP surface);
3. **Step budget** (`30` advisory steps vs. `100` official steps);
4. **CLI isolation and evaluator pinning**.

Accordingly, O1 quantifies the aggregate impact of moving from the unpinned Phase 1 stack to the pinned official replication protocol and infrastructure at fixed model family, without attributing that gain to a single component.
