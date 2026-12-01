# O2: Measurement Validity and Aggregation Sensitivity of the Frozen Baseline (`pkgfix2`)

**Sources**: `docs/campaign_analysis/dossier_neon_20261124/dati/{tentativi.csv, slot.csv, task.csv}` (`1,930` total attempts, `1,805` planned slots, `1,788` valid slots); machine-readable output in `o1_o2_computed.json`.

## 1. Causes of the `125` Extra Attempts and `17` Invalid Slots
- **`125` extra attempts** (`1,930` attempts vs. `1,805` planned slots; `144` total invalid attempts across `UNKNOWN`: `133`, `AGENT_EVIDENCE`: `8`, `INCONCLUSIVE_ENVIRONMENT`: `3`):
  - `APIError` (rate-limit / upstream): **`74`**
  - `APIError + DaytonaError`: **`27`**
  - `Interrupted`: **`24`**
  - Empty / unclassified infra error: **`14`**
  - `McpServerUnavailable`: **`2`**
  - `RuntimeError` / combined: **`3`**
- **`17` slots without a valid official verdict** (`1,805 - 1,788 = 17`):
  - `5` slots: deterministic `EVAL_ERROR` from `XDG_CONFIG_HOME=/opt/osw_xdg_unused` (`check_auto_saving_time` receives `None` on `pkgfix2`).
  - `5` slots: deterministic pre-agent `ENVIRONMENT_ERROR` from `_verify_launches` expecting a window for `google-chrome --no-startup-window`.
  - `5` slots: conditional `EVAL_ERROR` from guest `/wallpaper` URI `%20` decode bug (`UnidentifiedImageError` in `compare_images`).
  - `2` slots: unresolved `EVAL_ERROR` left unconverted by user decision (`2026-11-22`).

## 2. Partial Credit, Account/Time-of-Day Fixed Effects, and Intra-Task $\hat{\rho}$
- **Partial credit**: `60` valid runs received fractional rewards (`0 < r < 1`). Binary pass rate is **`70.94%`** vs. continuous mean reward **`73.33%`** (gap: **`+2.39 pp`**).
- **Account effect (within-task fixed effects, demeaned residuals)**:
  - `gpt1` (`n = 967`): `-0.0006`; `gpt2` (`n = 64`): `-0.0031`; `storico_home_default` (`n = 755`): `+0.0011` -> **negligible (`< 0.4 pp`)**.
- **Time-of-day effect (UTC 6h buckets, within-task fixed effects)**:
  - `00–05 UTC` (`n = 488`): `+0.0078`; `06–11 UTC` (`n = 368`): `-0.0082`; `12–17 UTC` (`n = 456`): `-0.0018`; `18–23 UTC` (`n = 474`): `0.0000` -> **negligible (`< 0.9 pp`)**.
- **Intra-task correlation $\hat{\rho}$ (ICC-1)**: **`0.8189`** across all `358` multi-slot tasks (`0.8158` non-E1; `0.8662` `mechanism_applicable`; `0.8002` `no_harm`).

## 3. Success Curve by Step Budget (`1,788` Valid Runs)

| Step Budget Cutoff | `<= 10` | `<= 20` | `<= 30` | `<= 50` | `<= 75` | `<= 100` (Official) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Pass Rate** | `47.65%` | `61.31%` | `66.85%` | `69.88%` | `70.88%` | **`70.94%`** |

`98.5%` of all official successes finish within `50` steps; steps `76–100` add only `+0.06 pp`.

## 4. Aggregation Sensitivity (`358` Tasks with `>= 1` Valid Slot)

| Aggregation Estimator | Value | Notes |
| :--- | :---: | :--- |
| **Task mean (`pass@1`)** | **`70.89%`** | Primary unbiased single-rollout estimator. |
| **Single run resampled (`2,000` draws)** | **`70.92%`** | `95%` empirical interval `[69.27%, 72.63%]` (`±1.7 pp` single-run sampling spread). |
| **Majority vote (`>= 3/5`)** | **`72.35%`** | `+1.46 pp` over `pass@1`. |
| **Best-of-5 (`pass@5`)** | **`77.09%`** | `+6.20 pp` over `pass@1` (bounded by high $\hat{\rho} = 0.8189$). |
