# O3 Full Null-Agent Audit Report (361 OSWorld-Verified Tasks)

- **Generated (UTC)**: `2026-12-01T19:34:27.734662+00:00`
- **Image**: `ghcr.io/longobucco/osworld-ab@sha256:5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e`
- **System tree**: `agent_computer_nullagent_pkgfix3c_official` (zero LLM calls, zero model quota)
- **Role**: Separate **`pkgfix3c` (`5d319f5f`)** reference audit (distinct from the frozen `pkgfix2` / `d44d8858` baseline; `pkgfix2` O3 runs in its own isolated directory).
- **Scope & Epistemic Guard**: Includes all 361 official OSWorld-Verified tasks strictly for **descriptive environment/evaluator auditing**; results are **NOT** used to select, filter, or modify the confirmatory E1 split.
- **Stop status**: `COMPLETED_NORMALLY`

## 1. Executive Summary

| Metric | Value |
|---|---:|
| Tasks completed | `361/361` |
| Verdicts breakdown | `{"ENVIRONMENT_ERROR": 1, "EVAL_ERROR": 11, "FAILURE": 342, "SUCCESS": 7}` |
| Null-agent `SUCCESS` (evaluator false positives) | **`7/361`** (`1.94%`) |
| Infeasible tasks (`infeasible_flag=1`) | `27` (`{"FAILURE": 27}`) |
| Infra/Eval/Harness errors | `12` |
| Synchronous cleanup verified (`ABSENT_DELETED`) | `359/361` (`22` needed >1 delete attempt) |
| Leaked sandboxes during run | `2` |
| Final post-run `STARTED`/`RUNNING` sandboxes | `0` (`[]`) |
| Provision time (mean / median / max) | `11.9s` / `12.0s` / `21.3s` |
| Setup time (mean / median / max) | `10.0s` / `8.2s` / `128.0s` |
| Null-agent + scoring (mean / median / max) | `93.3s` / `89.5s` / `207.1s` |
| Teardown + sync verify (mean / median / max) | `4.80s` / `3.74s` / `64.88s` |
| Wall time per task (mean / median / max) | `120.0s` / `114.4s` / `263.0s` |
| Total campaign wall time (`c=4`) | `2.34 h` (`140.4 min`) |
| Total Daytona VM-hours | `12.03 VM-h` |
| Estimated Daytona cost (`$0.3317/h`) | **`$3.99`** |

## 2. Null-Agent `SUCCESS` Tasks (Evaluator False Positives)

| # | Task ID | App | Infeasible | Score | Baseline Profile | Eval Reason |
|---:|---|---|---:|---:|---|---|
| 1 | `3299584d-8f11-4457-bf4c-ce98f7600250` | `chrome` | 0 | None | `sempre_success` | official exact_match -> 1.00 |
| 2 | `93eabf48-6a27-4cb6-b963-7d5fe1e0d3a9` | `chrome` | 0 | None | `sempre_success` | official ['match_in_list', 'is_expected_url_pattern_match'] -> 1.00 |
| 3 | `99146c54-4f37-4ab8-9327-5f3291665e1e` | `chrome` | 0 | None | `misto` | official exact_match -> 1.00 |
| 4 | `28cc3b7e-b194-4bc9-8353-d04c0f4d56d2` | `os` | 0 | None | `sempre_failure` | official exact_match -> 1.00 |
| 5 | `4d117223-a354-47fb-8b45-62ab1390a95f` | `os` | 0 | None | `sempre_success` | official check_include_exclude -> 1.00 |
| 6 | `b6781586-6346-41cd-935a-a6b1487918fc` | `os` | 0 | None | `sempre_success` | official is_utc_0 -> 1.00 |
| 7 | `9219480b-3aed-47fc-8bac-d2cffc5849f7` | `vscode` | 0 | None | `sempre_failure` | official check_python_file_by_test_suite -> 1.00 |

## 3. Infeasible Tasks (`infeasible_flag = 1`)

Total infeasible tasks audited: `27` — verdicts: `{"FAILURE": 27}`.
(`null_agent` emits `DONE`, not `INFEASIBLE`, so a sound infeasible evaluator scores `FAILURE`.)

All infeasible tasks scored `FAILURE` under `null_agent` (`0` anomalies).

## 4. App-Stratified Breakdown

| App | N | FAILURE | SUCCESS | Errors | Infeasible | Mean Wall (s) |
|---|---:|---:|---:|---:|---:|---:|
| `libreoffice_calc` | 73 | 73 | 0 | 0 | 2 | 120.5 |
| `chrome` | 65 | 55 | 3 | 7 | 3 | 120.3 |
| `libreoffice_impress` | 51 | 51 | 0 | 0 | 0 | 117.1 |
| `gimp` | 32 | 32 | 0 | 0 | 9 | 118.9 |
| `libreoffice_writer` | 31 | 31 | 0 | 0 | 1 | 115.6 |
| `os` | 31 | 27 | 3 | 1 | 5 | 117.3 |
| `vscode` | 30 | 29 | 1 | 0 | 4 | 121.7 |
| `thunderbird` | 20 | 18 | 0 | 2 | 1 | 123.4 |
| `multiapps` | 13 | 13 | 0 | 0 | 0 | 131.5 |
| `base_setup` | 11 | 9 | 0 | 2 | 2 | 123.4 |
| `vlc` | 4 | 4 | 0 | 0 | 0 | 127.8 |

## 5. Non-Standard Verdicts (Infra / Setup / Eval / Harness Errors)

| Task ID | App | Verdict | Setup Error | Error / Reason |
|---|---|---|---|---|
| `215dfd39-f493-4bc3-a027-8a97d72c61bf` | `chrome` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: TypeError: a bytes-like object is required, not 'NoneType') |
| `386dbd0e-0241-4a0a-b6a2-6704fba26b1c` | `chrome` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: TypeError: a bytes-like object is required, not 'NoneType') |
| `48c46dc7-fe04-4505-ade7-723cba1aa6f6` | `chrome` | `ENVIRONMENT_ERROR` | launched app(s) never started/rendered: google-chrome | launched app(s) never started/rendered: google-chrome |
| `8ba5ae7a-5ae5-4eab-9fcc-5dd4fe3abf89` | `base_setup` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: TypeError: a bytes-like object is required, not 'NoneType') |
| `9195653c-f4aa-453d-aa95-787f6ccfaae9` | `chrome` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: TypeError: a bytes-like object is required, not 'NoneType') |
| `a5bbbcd5-b398-4c91-83d4-55e1e31bbb81` | `chrome` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: TypeError: a bytes-like object is required, not 'NoneType') |
| `c2751594-0cd5-4088-be1b-b5f2f9ec97c4` | `thunderbird` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: UnidentifiedImageError: cannot identify image file '/private/var/folders/ |
| `d06f0d4d-2cd5-4ede-8de9-598629438c6e` | `chrome` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: TypeError: a bytes-like object is required, not 'NoneType') |
| `dfac9ee8-9bc4-4cdc-b465-4a4bfcd2f397` | `thunderbird` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: Exception: Setup step 1 failed: _download_setup - Upload failed with stat |
| `ec4e3f68-9ea4-4c18-a5c9-69f89d1178b3` | `os` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: SyntaxError: invalid syntax (<string>, line 0)) |
| `efcf0d81-0835-4880-b2fd-d866e8bc2294` | `base_setup` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: UnidentifiedImageError: cannot identify image file '/private/var/folders/ |
| `f3977615-2b45-4ac5-8bba-80c17dbe2a37` | `chrome` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: TypeError: a bytes-like object is required, not 'NoneType') |

## 6. Residual / Leaked Sandboxes Audit

- Leaked during run: `2`
  - `36037439` sandbox `fe772857-4a4b-4fe8-a5c0-963a28c653d7` status=`LEAKED_ACTIVE` detail=`attempt 4 list err: Failed to list sandboxes: HTTPSConnectionPool(host='app.daytona.io', port=443): Max retries exceeded with url: /api/sandbox (Caused by NameResolutionError("HTTPSConnection(host='app.daytona.io', port=443): Failed to resolve 'app.daytona.io' ([Errno 8] nodename nor servname provided, or not known)"))`
  - `3680a5ee` sandbox `530bba24-ac79-4963-be8a-720e43c01e84` status=`LEAKED_ACTIVE` detail=`attempt 4 list err: Failed to list sandboxes: HTTPSConnectionPool(host='app.daytona.io', port=443): Max retries exceeded with url: /api/sandbox (Caused by NameResolutionError("HTTPSConnection(host='app.daytona.io', port=443): Failed to resolve 'app.daytona.io' ([Errno 8] nodename nor servname provided, or not known)"))`
- Final `STARTED`/`RUNNING` sandboxes: `[]`

## 7. Infrastructure Outage Window (`14:04–15:00 UTC`) — `NameResolutionError` Classification

- **Incident window**: `2026-12-01 14:04–15:00 UTC` (first run attempt of `o3_full_361`).
- **Root cause**: Transient host DNS/network outage preventing resolution of `app.daytona.io` (`HTTPSConnectionPool(host='app.daytona.io', port=443): Max retries exceeded ... NameResolutionError`). Zero disk/`/Volumes`/`TOSHIBA` errors occurred.
- **Classification**: All **`278`** failed sandbox-creation episodes during this window are classified as **infrastructure errors without verdict** (`INFRA_NO_VERDICT`, slots to be re-executed) — **not** as evaluator or harness verdicts (`HARNESS_EXCEPTION`).
- **Exclusion from statistics**: All `278` slots were re-executed in the resume run (`2026-12-01 16:36–19:34 UTC`), and the `278` outage attempts are **strictly excluded** from all statistics in Sections 1–5 (computed over the `361/361` executed tasks: `342 FAILURE`, `7 SUCCESS`, `11 EVAL_ERROR`, `1 ENVIRONMENT_ERROR`).


