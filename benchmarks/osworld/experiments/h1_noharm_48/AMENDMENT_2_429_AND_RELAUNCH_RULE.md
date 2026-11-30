# Protocol Amendment 2: 429 Burst Rule, Relaunch Cap, and Sensitivity Analysis (`h1_noharm_48`)

**Amendment timestamp (UTC)**: `2026-11-30T23:23:00+00:00`  
**Timing**: Frozen mid-run after Pair 15 + Pair 16 (`A0-pkgfix3`), **strictly before reading any outcomes**, applied symmetrically to both arms.

## 1. Amended Rules
1. **HTTP `429` Burst Stop & Stepped Cooldown**:
   - Stop on **`2` consecutive `429`s** OR **`>= 3` `429`s within `10` consecutive episodes** (replacing cumulative `total_429 >= 3`).
   - Stepped cooldown after each non-stopping `429`: **`60 s` / `120 s` / `300 s`**, logged in `h1_noharm_manifest.jsonl`.
   - `Retry-After` response header extracted from `codex_stderr.txt` and logged when present.
2. **Relaunch Cap**:
   - Raised from `6` to **`12`** total across `48` pairs (`96` base runs), strictly for pre-defined infrastructure invalidity only, never outcome-based.
   - Any pair that does not complete validly in both arms is excluded in full and reported.
3. **Reporting & Sensitivity**:
   - Report `429`s, relaunches, and duration per arm (`A0-pkgfix3` vs `A0-clean-H1`).
   - Report sensitivity analysis restricted to pairs without relaunches, explicitly declaring selection-bias risk toward shorter episodes.

## 2. Frozen Provenance
- Diff: `amendment_2_diff.patch`
- Checksums: `SHA256SUMS_H1_NOHARM_AMENDMENT_2.txt`
