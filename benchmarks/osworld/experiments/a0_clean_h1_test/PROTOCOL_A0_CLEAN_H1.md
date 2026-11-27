# Pre-Registered Protocol: `A0-clean-H1` vs. `A0-pkgfix3` (`19` Non-E1 Historical Violation Tasks × `2` Reps)

**Status**: FROZEN OFFLINE — PENDING USER LAUNCH APPROVAL (zero runs executed).

## 1. Exact Arm Definition and Integration Point
- **Arm name**: `A0-clean-H1` (`OSW_ASTRA_ARM=a0_clean_h1`, `OSW_ASTRA_SYSTEM_SUFFIX=pkgfix3d`).
- **Integration point**: `benchmarks/osworld/arms.py` -> `A0_CLEAN_H1_CARD` registered in `ADDENDA["a0_clean_h1"]`. Zero changes to existing frozen arms, `ARM_TOOLS` (empty: `computer`-only), `BOUNCE_ARMS`, or evaluators.
- **Exact verbatim text**:
  > *"Tool-surface contract: use only the `computer` tool and permitted MCP resource functions to interact with the desktop. Do not call any built-in or host-side tool (such as `clock`, `apply_patch`, `file_change`, or `exec`). Perform all file edits, time checks, and shell commands inside the Ubuntu desktop through `computer`."*
- **Zero evaluator/gold leakage**: Contains no evaluator, checker, reward, score, task-specific, or environment-specific hints; strictly restates the official `computer`-only tool surface already enforced by `runners/gpt_astra.py`.
- **Frozen diff & hashes**: Recorded in `a0_clean_h1_arms.diff` and `SHA256SUMS_H1_PROTOCOL.txt`.

## 2. Experimental Design (`h1_schedule_19x2.json`)
- **Population**: All **`19` non-E1 tasks** with historical tool-surface violations in `pkgfix2` (`0` overlap with the `55` E1 tasks; `4` E1 violation tasks explicitly excluded).
- **Structure**: `A0-pkgfix3` vs. `A0-clean-H1`, **`2` repetitions per task** = **`38` pairs (`76` base runs**, max `82` with `+6` infra-only relaunches).
- **Balanced crossover order**: Exact `19` AB / `19` BA (`seed = 20261127`), with each task running `AB` in one repetition and `BA` in the other.
- **Operational rules (identical to Phase 1)**:
  - `gpt1` (`prolite`) weekly subscription quota ONLY; **hard pre-block stop if `active_used_pct > 77%`** (min `20%` residual quota; `3.0%` reserve per `6`-pair block); `week_used=None` NEVER treated as unlimited.
  - Blinded checkpoint after Pair 19 (Rep 1 complete); calibrated $\Delta_{\text{FD}}$ rule; stop on `2` consecutive or `>= 3` total `429`s; post-run Daytona sandbox deletion verified on every run.
  - Experimental results deadline: **2026-12-11** (`15–18` Dec writing only).

## 3. Pre-Registered Endpoints and Power Analysis (`n = 19`, `R = 2`)
- **Primary Endpoint**: Paired **tool-surface violation rate per run** (`tool_surface_violation_official_failure`, `A0-clean-H1` minus `A0-pkgfix3`, task-clustered). Success criterion: `>= 70%` relative reduction in violations vs. paired `A0-pkgfix3`.
- **Secondary Endpoint**: Paired **official pass rate (`SUCCESS`)** (`A0-clean-H1` minus `A0-pkgfix3`, task-clustered). Non-significant `p >= 0.05` is classified as **`INCONCLUSIVE`**, never `NEGATIVE`.
- **Power (two-sided $\alpha = 0.05$, $N = 19$, $R = 2$, across $\rho \in \{0.0, 0.3, 0.5, 0.8158\}$)** — exact values in `protocol_h1_frozen.json`:
  - Primary violation reduction (`-33 pp`, `p10=0.35, p01=0.02`): **`0.9784`** ($\rho=0$), **`0.9372`** ($\rho=0.3$), **`0.9016`** ($\rho=0.5$), **`0.8400`** ($\hat{\rho}=0.8158$).
  - Primary violation reduction (`-23 pp`, `p10=0.25, p01=0.02`): **`0.8606`** ($\rho=0$), **`0.7608`** ($\rho=0.3$), **`0.7001`** ($\rho=0.5$), **`0.6172`** ($\hat{\rho}=0.8158$).
  - Secondary pass-rate gain (`+18 pp`, `p10=0.20, p01=0.02`): **`0.7264`** ($\rho=0$), **`0.5524`** ($\rho=0.5$), **`0.4766`** ($\hat{\rho}=0.8158$); (`+12 pp`: `0.4915 / 0.3533 / 0.3014`).

## 4. Quota and Duration Forecasts (From Phase 1 Empirical Data)
Phase 1 (`69` runs on `pkgfix3d`, `gpt1`): **`0.1159%/run`** weekly quota (`+8%` total), **`5.04 min/run`** mean wall clock (`5.83 h` total).
- **`76` base runs (`82` max)**:
  - **Quota**: Expected **`8.81%`** (`9.51%` at `82` runs); conservative upper (`0.175%/run`): **`13.30%`**.
  - **Duration (serial, `concurrency = 1`)**: Expected **`6.39 hours`** (`6.89 h` at `82` runs).
  - **Schedule fit**: Current `gpt1` usage is `58%` (`42%` residual, reset Mon `2026-11-30 15:52 CET`). Projected post-H1 usage is **`66.8%`** (conservative `71.3%`), fitting cleanly under the `77%` pre-block cap before Nov 30 (or with `0%` starting usage right after the Nov 30 reset).
