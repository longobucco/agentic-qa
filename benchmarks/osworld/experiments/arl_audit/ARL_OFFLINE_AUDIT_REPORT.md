# Offline Audit Report: Action-Recovery Loop (ARL v1) for GPT6-Astra

**Recommendation: `NO-GO`** (trigger not supported by the data; do not implement ARL v1 in the production runner and do not launch smoke or pilot runs).

All analysis was performed strictly offline on existing `A0` (`pkgfix3`) trajectories (`conversation.jsonl`, `result.json`, `eval.json`). Zero LLM calls, zero Daytona sandboxes, zero edits to frozen candidates/protocols, and zero access to the 55 E1 confirmation tasks.

---

## 1. Verified Runner Integration Point

- **Action/observation boundary**: `benchmarks/osworld/mcp/official_computer.py` (`ComputerSession.call`, lines 176–189) and `benchmarks/osworld/mcp/server.py` (`computer`, lines 55–78).
- **In-turn delivery feasibility**: `computer()` returns a list of MCP items `[("text", "Success"), ("image", shot_png), ("text", "[Current step: N/M]")]` (verified in `conversation.jsonl` `item.completed` events). Appending an extra `("text", recovery_message)` item inside `server.py` (gated by `OSW_ASTRA_ARM=arl` via `mcp_child_env` in `benchmarks/osworld/runners/common.py`, lines 90–108) would deliver the recovery prompt inside the ordinary Codex turn without extra turns, session resume, a second model, or changes to `A0-pkgfix3`.
- **Feasibility conclusion**: Integration is technically feasible. The `NO-GO` decision rests on the empirical absence of the target stall signal in archived `GPT6-Astra` trajectories.

---

## 2. Pre-Registered Audit Set, Scope Limits, and Count Reconciliation

Built solely from metadata (`build_audit_set.py`, `seed = 20261126`, frozen in `audit_set_frozen.json`) before inspecting any trajectory:
- **Calibration Set**: `24` episodes (`12 FAILURE`, `12 SUCCESS`) across `18` unique tasks (`6` paired `FAIL`/`SUCC` on the same task) and `7+` apps (`vscode`, `libreoffice_calc`, `thunderbird`, `chrome`, `gimp`, `os`, `vlc`).
- **Verification Set**: `24` episodes (`12 FAILURE`, `12 SUCCESS`) across `18` unique tasks strictly disjoint from Calibration (`6` paired `FAIL`/`SUCC` on the same task) and `7+` apps (`chrome`, `os`, `libreoffice_impress`, `vscode`, `libreoffice_writer`, `vlc`, `thunderbird`, `calc`).
- **Exclusions verified**: `e1_overlap = 0`, `calib_verify_task_overlap = 0`.
- **Reconciliation of `pkgfix3pilot_official` non-E1 failures (`23` vs `27`)**: The robustness sweep over `agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_official` (excluding E1, requiring `AGENT_EVIDENCE` and `conversation.jsonl`) covers **`27` `FAILURE` episodes** across **`23` unique tasks** (4 pilot tasks — `185f29bd`, `3a7c8185`, `42f4d1c7`, `aceb0368` — had 2 `FAILURE` repetitions each).
- **Scope limits**: The audit is restricted to locally archived `pkgfix3` `A0` trajectories (`pkgfix3pilot_official` and `protocol361img3_official`) with complete `conversation.jsonl` recordings, enriched for paired `FAIL`/`SUCC` tasks to design and verify the trigger rather than to estimate full-benchmark prevalence.

---

## 3. Causal Replay Results (`replay_audit.py` -> `replay_results.json`)

Strictly causal replay: at each step `t`, the detector only receives `actions[0..t]` and PNG screenshots `images[0..t]` (excluding top 32px OS status bar from global pixel diff).

| Detector Variant | Calibration (`12 FAIL` / `12 SUCC`) | Verification (`12 FAIL` / `12 SUCC`) | Robustness: All `27` non-E1 `pkgfix3pilot` `FAILURE` Episodes (`23` tasks) |
| :--- | :---: | :---: | :---: |
| **`A_pointer_k3_w5`** (ARL v1 spec: `3` pointer clicks ± `wait` within `50px` in `5`-step window, `g_chg <= 0.8%`, `roi_chg <= 2.0%`) | `0/12` FAIL, `0/12` SUCC | **`0/12` FAIL** (`95% CP CI: [0.0000, 0.2646]`), `0/12` SUCC | **`0/27`** (`95% CP CI: [0.0000, 0.1277]`) |
| **`B_pointer_k2_w4`** (relaxed: `2` pointer clicks ± `wait` within `50px` in `4`-step window, `g_chg <= 0.5%`, `roi_chg <= 1.5%`) | `0/12` FAIL, `0/12` SUCC | **`0/12` FAIL** (`95% CP CI: [0.0000, 0.2646]`), `0/12` SUCC | `2/27` (`7.4%`) |
| **`C_no_change_streak_k3`** (broad diagnostic: `3` consecutive non-type/non-scroll/non-ctrl+s active steps with `g_chg <= 0.1%`) | `1/12` FAIL, `1/12` SUCC | `1/12` FAIL, `2/12` SUCC | `2/27` (`7.4%`) |

Exact two-sided Clopper-Pearson 95% binomial intervals for zero observed triggers:
- Verification `FAILURE` set (`0/12`): **`[0.0000, 0.2646]`**.
- All non-E1 `pkgfix3pilot` `FAILURE` episodes (`0/27`): **`[0.0000, 0.1277]`**.

---

## 4. Detailed Audit of Triggered Cases and False Alarms (Mode C)

| Split & Verdict | Task UUID (App, Run) | Trigger Step / Total | Matched Steps & Actions | Assessment |
| :--- | :--- | :---: | :--- | :--- |
| Calib `SUCCESS` | `aceb0368` (`thunderbird`, `run_5`) | `4 / 42` | `s2: win+e+wait`, `s3: ctrl+alt+d+wait`, `s4: ctrl+o` (`g_chg = 0.0`) | **False alarm**: initial window-focus probing; agent switches strategy autonomously and succeeds (`1.0`). |
| Calib `FAILURE` | `d1acdb87` (`os`, `run_2`) | `9 / 49` | `s7: right_click`, `s8: alt+Tab+wait`, `s9: alt+F2+wait` (`g_chg <= 4e-5`) | **Not a repetitive control stall**: agent already varies shortcuts, continues for 40 steps, fails on `compare_table -> 0.00`. |
| Verify `SUCCESS` | `36037439` (`os`, `run_3`) | `10 / 53` | `s8: Super_L`, `s9: right_click`, `s10: Escape+ctrl+alt+d` (`g_chg <= 2.8e-4`) | **False alarm**: initial desktop/focus navigation; agent recovers autonomously and succeeds (`1.0`). |
| Verify `SUCCESS` | `6f4073b8` (`calc`, `run_5`) | `8 / 40` | `s6: right_click`, `s7: alt+Tab`, `s8: Alt_L+Tab+wait` (`g_chg <= 4e-5`) | **False alarm**: initial window focus probing; agent succeeds (`1.0`). |
| Verify `FAILURE` | `2fe4b718` (`vlc`, `run_4`) | `4 / 88` | `s2: alt+Tab`, `s3: alt+Tab+wait`, `s4: Escape+left_click` (`g_chg <= 9e-5`) | **Not a timely recoverable stall**: early focus probing at step 4; episode runs 84 more steps and fails on `compare_images -> 0.00`. |

### Failure Modes Observed in the 12 Verification `FAILURE` Episodes
- `9 / 12` terminated with `DONE` in `7–23` steps (`5990457f`, `3b27600c` r=0.67, `04578141`, `6ed0a554`, `88fe4b2d`, `0a211154`, `bb83cab4` r=0.21, `bba3381f`): content, layout, formatting, or semantic errors without a visible UI stall.
- `3 / 12` terminated with `FAIL` (`42d25c08`, `f8369178`, `36037439`, plus `2fe4b718` at 88 steps): none exhibited repeated clicks stuck on an unresponsive control.
- **Behavioral observation**: `GPT6-Astra` batches most interactions (`click + type + key`) and already switches actions autonomously within 1–2 turns when a control does not respond.

---

## 5. Final Recommendation: `NO-GO`

- **Pre-declared threshold**: `>= 3` timely, plausibly recoverable stalls on the disjoint Verification Set across `>= 2` applications without counterproductive false alarms on `SUCCESS` episodes.
- **Observed**: `0 / 12` timely recoverable stalls under ARL v1 (`95% CI: [0.0000, 0.2646]`) and `0 / 27` across all non-E1 `pkgfix3pilot` `FAILURE` episodes (`95% CI: [0.0000, 0.1277]`), while broadening to `C_no_change_streak_k3` triggers `2 / 12` false alarms on `SUCCESS` episodes.
- **Conclusion**: **ARL v1 trigger is not supported by the data (`NO-GO`)**. Do not implement or run ARL v1 online.
