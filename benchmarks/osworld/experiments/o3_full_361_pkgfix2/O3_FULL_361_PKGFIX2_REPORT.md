# O3 Full Null-Agent Audit Report — pkgfix2 (361 OSWorld-Verified Tasks)

- **Generated (UTC)**: `2026-12-02T03:57:45.462810+00:00`
- **Image**: `ghcr.io/longobucco/osworld-ab@sha256:d44d8858ae60adcc81db7d4c2241f0c8b2c910ee1a25479856b092169967c33b`
- **System tree**: `agent_computer_nullagent_official` (zero LLM calls, zero model quota)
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
| Synchronous cleanup verified (`ABSENT_DELETED`) | `361/361` (`32` needed >1 delete attempt) |
| Leaked sandboxes during run | `0` |
| Final post-run `STARTED`/`RUNNING` sandboxes | `1` (`['4bb52dc2-7cc1-439f-bbfc-e9482637f8fd']`) |
| Provision time (mean / median / max) | `11.4s` / `11.0s` / `54.7s` |
| Setup time (mean / median / max) | `8.6s` / `7.7s` / `126.3s` |
| Null-agent + scoring (mean / median / max) | `90.4s` / `86.3s` / `207.5s` |
| Teardown + sync verify (mean / median / max) | `3.79s` / `3.70s` / `9.95s` |
| Wall time per task (mean / median / max) | `114.1s` / `109.1s` / `232.9s` |
| Total campaign wall time (`c=4`) | `5.73 h` (`343.5 min`) |
| Total Daytona VM-hours | `11.44 VM-h` |
| Estimated Daytona cost (`$0.3317/h`) | **`$3.80`** |

## 2. Null-Agent `SUCCESS` Tasks (Evaluator False Positives)

| # | Task ID | App | Infeasible | Score | Baseline Profile | Eval Reason |
|---:|---|---|---:|---:|---|---|
| 1 | `3299584d-8f11-4457-bf4c-ce98f7600250` | `chrome` | 0 | None | `sempre_success` | official exact_match -> 1.00 |
| 2 | `93eabf48-6a27-4cb6-b963-7d5fe1e0d3a9` | `chrome` | 0 | None | `sempre_success` | official ['match_in_list', 'is_expected_url_pattern_match'] -> 1.00 |
| 3 | `99146c54-4f37-4ab8-9327-5f3291665e1e` | `chrome` | 0 | None | `misto` | official exact_match -> 1.00 |
| 4 | `ef9d12bd-bcee-4ba0-a40e-918400f43ddf` | `libreoffice_impress` | 0 | None | `sempre_success` | official check_left_panel -> 1.00 |
| 5 | `28cc3b7e-b194-4bc9-8353-d04c0f4d56d2` | `os` | 0 | None | `sempre_failure` | official exact_match -> 1.00 |
| 6 | `4d117223-a354-47fb-8b45-62ab1390a95f` | `os` | 0 | None | `sempre_success` | official check_include_exclude -> 1.00 |
| 7 | `b6781586-6346-41cd-935a-a6b1487918fc` | `os` | 0 | None | `sempre_success` | official is_utc_0 -> 1.00 |

## 3. Infeasible Tasks (`infeasible_flag = 1`)

Total infeasible tasks audited: `27` — verdicts: `{"FAILURE": 27}`.
(`null_agent` emits `DONE`, not `INFEASIBLE`, so a sound infeasible evaluator scores `FAILURE`.)

All infeasible tasks scored `FAILURE` under `null_agent` (`0` anomalies).

## 4. App-Stratified Breakdown

| App | N | FAILURE | SUCCESS | Errors | Infeasible | Mean Wall (s) |
|---|---:|---:|---:|---:|---:|---:|
| `libreoffice_calc` | 73 | 73 | 0 | 0 | 2 | 115.5 |
| `chrome` | 65 | 55 | 3 | 7 | 3 | 114.1 |
| `libreoffice_impress` | 51 | 49 | 1 | 1 | 0 | 112.6 |
| `gimp` | 32 | 32 | 0 | 0 | 9 | 116.3 |
| `libreoffice_writer` | 31 | 31 | 0 | 0 | 1 | 115.0 |
| `os` | 31 | 27 | 3 | 1 | 5 | 109.2 |
| `vscode` | 30 | 30 | 0 | 0 | 4 | 113.9 |
| `thunderbird` | 20 | 19 | 0 | 1 | 1 | 110.8 |
| `multiapps` | 13 | 13 | 0 | 0 | 0 | 118.2 |
| `base_setup` | 11 | 9 | 0 | 2 | 2 | 117.5 |
| `vlc` | 4 | 4 | 0 | 0 | 0 | 115.7 |

## 5. Non-Standard Verdicts (Infra / Setup / Eval / Harness Errors)

| Task ID | App | Verdict | Setup Error | Error / Reason |
|---|---|---|---|---|
| `215dfd39-f493-4bc3-a027-8a97d72c61bf` | `chrome` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: TypeError: a bytes-like object is required, not 'NoneType') |
| `2cd43775-7085-45d8-89fa-9e35c0a915cf` | `libreoffice_impress` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: TypeError: expected str, bytes or os.PathLike object, not NoneType) |
| `386dbd0e-0241-4a0a-b6a2-6704fba26b1c` | `chrome` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: TypeError: a bytes-like object is required, not 'NoneType') |
| `48c46dc7-fe04-4505-ade7-723cba1aa6f6` | `chrome` | `ENVIRONMENT_ERROR` | launched app(s) never started/rendered: google-chrome | launched app(s) never started/rendered: google-chrome |
| `8ba5ae7a-5ae5-4eab-9fcc-5dd4fe3abf89` | `base_setup` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: TypeError: a bytes-like object is required, not 'NoneType') |
| `9195653c-f4aa-453d-aa95-787f6ccfaae9` | `chrome` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: TypeError: a bytes-like object is required, not 'NoneType') |
| `a5bbbcd5-b398-4c91-83d4-55e1e31bbb81` | `chrome` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: TypeError: a bytes-like object is required, not 'NoneType') |
| `c2751594-0cd5-4088-be1b-b5f2f9ec97c4` | `thunderbird` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: UnidentifiedImageError: cannot identify image file '/private/var/folders/ |
| `d06f0d4d-2cd5-4ede-8de9-598629438c6e` | `chrome` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: TypeError: a bytes-like object is required, not 'NoneType') |
| `ec4e3f68-9ea4-4c18-a5c9-69f89d1178b3` | `os` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: SyntaxError: invalid syntax (<string>, line 0)) |
| `efcf0d81-0835-4880-b2fd-d866e8bc2294` | `base_setup` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: UnidentifiedImageError: cannot identify image file '/private/var/folders/ |
| `f3977615-2b45-4ac5-8bba-80c17dbe2a37` | `chrome` | `EVAL_ERROR` |  | no eval_state captured (official eval errored: TypeError: a bytes-like object is required, not 'NoneType') |

## 6. Residual / Leaked Sandboxes Audit

- Leaked during run: `0`
- Final `STARTED`/`RUNNING` sandboxes: `['4bb52dc2-7cc1-439f-bbfc-e9482637f8fd']`

