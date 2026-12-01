# O3 No-Model Pilot Report (10 Stratified Non-E1 Tasks)

- **Generated (UTC)**: `2026-12-01T08:45:48.128415+00:00`
- **Image**: `ghcr.io/longobucco/osworld-ab@sha256:5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e`
- **System tree**: `agent_computer_nullagent_pkgfix3c_official` (zero LLM calls, zero model quota)
- **Stratification**: 10 non-E1 tasks (1 per top-10 app bucket, `seed=20261201`, `0` E1 overlap)
- **Concurrency**: `1` Daytona sandbox (serial), executed while Block B was paused

## 1. Summary Metrics

| Metric | Value |
|---|---:|
| Tasks completed | `10/10` |
| Verdicts breakdown | `{"FAILURE": 10}` |
| Sandbox cleanup verified (`ABSENT_DELETED`) | `9/10` auto-deleted (`1/10` leaked `889e2423` caught & deleted post-pilot -> `10/10` `ABSENT_DELETED`) |
| Provision time (mean / median / max) | `11.8s` / `11.4s` / `14.3s` |
| Setup time (mean / median / max) | `8.9s` / `8.1s` / `17.5s` |
| Null-agent + scoring time (mean / median) | `91.6s` / `85.5s` |
| Teardown time (mean / median / max) | `0.65s` / `0.71s` / `1.04s` |
| Total wall time per task (mean / median / max) | `113.0s` / `106.1s` / `169.1s` |
| Pilot total wall time | `18.83 min` (`0.314 h`) |
| Estimated Daytona cost (`$0.3317/h`) | `$0.1041` |

## 2. Full O3 (361 Tasks) Extrapolation & Sustainable Concurrency

- **Estimated total VM-hours (361 tasks)**: `11.33 VM-h` (projected Daytona cost: `~$3.76`).
- **Wall-clock time at `c=1` (serial)**: `11.33 h`.
- **Wall-clock time at `c=4` sandboxes**: `2.83 h` (safe ceiling alongside 1 serial Block B sandbox = 5 total sandboxes).
- **Wall-clock time at `c=6` sandboxes**: `1.89 h` (if run standalone with no other campaign active).
- **Cleanup reliability (critical pilot finding)**:
  - **9/10 tasks (Tasks 2–10)** deleted cleanly via `sb.delete()`, with a `~1–2 s` asynchronous removal lag in Daytona's `client.list()` API (each task's sandbox was briefly visible immediately after `sb.delete()`, then transitioned to `ABSENT_DELETED` before the next task completed; Task 10 `c50ba46b` verified `ABSENT_DELETED` post-pilot).
  - **1/10 task (Task 1, `26a8440e`, sandbox `889e2423-36d1-45ee-9eec-45ffe3168a3f`)** remained `SandboxState.STARTED` after `osworld_environment`'s fire-and-forget `try: sb.delete() except Exception: pass` block returned in `0.35 s`. It was caught by the post-pilot Daytona audit at `09:46 CET` (`~20 min` runtime, `~$0.11` extra cost), manually deleted, and verified `ABSENT_DELETED` (`0` running sandboxes, exact `65`-sandbox historical baseline restored).
  - **Requirement before full O3 (361 tasks)**: any full O3 launcher MUST enforce a synchronous post-teardown delete-and-verify loop (with `list(client.list())` materialization and retry on residual `STARTED` sandboxes) rather than relying on `osworld_environment`'s silent `except Exception: pass`.
  - **Note on verdicts**: `10/10` scored `FAILURE` (zero false-positive `SUCCESS` on untouched desktop, including infeasible task `2e6f678f` since `null_agent` emits `DONE` rather than `INFEASIBLE`). Task 10 (`82e3c869`, `multiapps`) took `149.3 s` in `null+eval` due to 404 retries on missing output files during `eval_state` capture, still returning `FAILURE` cleanly.

## 3. Per-Task Results

| # | Task ID | App | Infeasible | Provision (s) | Setup (s) | Null+Eval (s) | Teardown (s) | Total (s) | Verdict | Score | Active SBs | Est USD |
|---:|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|
| 1 | `26a8440e` | `libreoffice_calc` | 0 | 11.1 | 10.8 | 87.7 | 0.35 | 109.9 | `FAILURE` | N/A | 1 | `$0.0101` |
| 2 | `f79439ad` | `chrome` | 0 | 11.1 | 10.3 | 86.4 | 1.04 | 108.8 | `FAILURE` | N/A | 2 | `$0.0100` |
| 3 | `4ed5abd0` | `libreoffice_impress` | 0 | 13.2 | 6.5 | 87.6 | 0.52 | 107.7 | `FAILURE` | N/A | 2 | `$0.0099` |
| 4 | `2e6f678f` | `gimp` | 1 | 12.2 | 9.2 | 82.8 | 0.31 | 104.5 | `FAILURE` | N/A | 2 | `$0.0096` |
| 5 | `0e763496` | `libreoffice_writer` | 0 | 11.6 | 5.5 | 86.0 | 0.74 | 103.8 | `FAILURE` | N/A | 2 | `$0.0096` |
| 6 | `3f05f3b9` | `os` | 0 | 14.3 | 17.5 | 85.0 | 0.81 | 117.5 | `FAILURE` | N/A | 2 | `$0.0108` |
| 7 | `510f64c8` | `vscode` | 0 | 10.7 | 6.4 | 84.3 | 0.71 | 102.1 | `FAILURE` | N/A | 2 | `$0.0094` |
| 8 | `10a730d5` | `thunderbird` | 0 | 12.0 | 8.2 | 83.6 | 0.72 | 104.5 | `FAILURE` | N/A | 2 | `$0.0096` |
| 9 | `5ac2891a` | `base_setup` | 0 | 11.1 | 7.2 | 83.1 | 0.50 | 101.9 | `FAILURE` | N/A | 2 | `$0.0094` |
| 10 | `82e3c869` | `multiapps` | 0 | 11.1 | 8.0 | 149.3 | 0.82 | 169.1 | `FAILURE` | N/A | 2 | `$0.0156` |

