# Protocol Amendment 3 (Reduced): Block B Relaunch Cap Raised to 24 (gpt1-Only)

- **Effective timestamp**: `2026-12-01T14:01:00Z` (`2026-12-01 15:01 CET`)
- **Applies to**: `h1_noharm_blockB_60` (`A0-pkgfix3` vs `A0-clean-H1`, 60 fresh non-E1 pairs), prior to resuming from **Pair 33** (`32/60` valid pairs completed; outcomes remain strictly unread/blinded).
- **Approval**: Explicitly approved by the PI (`2026-12-01 15:00 CET`) following the second `STOP_429_BURST` at Pair 33 (`9/12` relaunches consumed, `gpt1` at `15%` weekly usage, `gpt2` returning HTTP `401`).

## Amended Rules
1. **Single account (`gpt1` only)**: Block B remains strictly on **`gpt1`** (`chain1`); **`gpt2` is NOT used**.
2. **Relaunch cap raised from `12` to `24`**:
   - `MAX_RELAUNCHES` in `run_h1_noharm_blockB.py` is increased from `12` to **`24`**.
   - Maximum **2 attempts per arm per pair** (`run_slot` 1 and 2) remains unchanged.
   - Relaunches remain restricted exclusively to **pre-defined infrastructure invalidity** (`HTTP 429` / `INFRA_FLAKE` / missing valid `AGENT_EVIDENCE` verdict).
   - If a pair still fails to complete within 2 attempts per arm, the entire pair is excluded and reported.
3. **`429` stop and cooldown rules unchanged**:
   - Stop on **2 consecutive `429`s** or **`>= 3` `429`s within 10 consecutive episodes** (`STOP_429_BURST`, exit `9`).
   - Stepped cooldowns `60 / 120 / 300 s` unchanged.
   - **Resume condition**: resume from Pair 33 only **after** full O3 (361 tasks) finishes, guaranteeing **`>= 60` minutes** of `gpt1` cooldown.
   - If a new `STOP_429_BURST` occurs after resuming under the cap of `24`, **stop immediately and report** (do not auto-relaunch).
4. **Blinding & Reporting**:
   - Outcomes of Block B Pairs `1–32` were **not read** prior to freezing this amendment.
   - The final pooled A+B report will explicitly report **`429` counts, relaunches, and duration per arm** (alongside the no-relaunch sensitivity analysis and the selection-toward-short-episodes caveat).
5. **Invariants**:
   - Quota stop rule (`used_pct + block_reserve > 77%`), Amendment 1 (contamination false-positive rule), pinned `pkgfix3` image digest, and E1 launch moratorium remain unchanged.
