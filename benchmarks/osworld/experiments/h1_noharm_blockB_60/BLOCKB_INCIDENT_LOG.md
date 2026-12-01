# Block B (`h1_noharm_blockB_60`) Incident Log

**Last updated**: `2026-12-01T08:20:00+00:00` (Pairs `1–4` valid completed; paused at Pair `5` for 45-min `429` cooldown).

| # | UTC Timestamp | Pair | Task ID | Arm | Event / Exit Code | Cause | Counted as Valid Episode? |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- | :---: |
| 1 | `2026-12-01T07:22:02Z` | `1` | `6ada715d` | `A0-pkgfix3` | `STOP_INFRA_DEFECT` (launcher exit `4`; `benchmarks.osworld.run` exit `0` in `17.1 s`) | Transient macOS DNS `NameResolutionError: Failed to resolve 'app.daytona.io'` during sandbox creation; `run_1/infra_error.json` (`INFRA_FLAKE`, `DaytonaError`), `0` LLM tokens used. Cleaned before fresh launch. | **No** (`0` valid episodes) |
| 2 | `2026-12-01T07:28:24Z` | `1` | `6ada715d` | `A0-pkgfix3` | `is_valid: false` (slot `1`, `292.5 s`) | Pre-defined infrastructure invalidity; relaunched to slot `2` (`200.0 s`, valid). | **No** (replaced by valid slot `2`) |
| 3 | `2026-12-01T07:42:20Z` | `3` | `0ed39f63` | `A0-pkgfix3` | `is_valid: false`, `is_429: true` (slot `1`, `92.0 s`) | HTTP `429` rate limit (`retry_after: null`); `60 s` cooldown applied -> relaunched to slot `2` (`309.6 s`, valid). | **No** (replaced by valid slot `2`) |
| 4 | `2026-12-01T07:52:36Z` | `4` | `6f56bf42` | `A0-clean-H1` | `is_valid: false`, `is_429: true` (slot `1`, `91.5 s`) | HTTP `429` rate limit (`retry_after: null`); `120 s` cooldown applied -> relaunched to slot `2` (`324.3 s`, valid). | **No** (replaced by valid slot `2`) |
| 5 | `2026-12-01T08:04:54Z` | `5` | `8ea73f6f` | `A0-pkgfix3` | `STOP_429_BURST` (launcher exit `9`, `win10_429 == 3`, slot `1`, `102.9 s`) | 3rd HTTP `429` within 10 consecutive episodes (`retry_after: null`); execution halted per Amendment 2. | **No** (pending slot `2` relaunch after cooldown) |

**Verification**: None of the `5` incidents above counted as a valid episode (`0/5`). All `4` completed pairs (`Pairs 1–4`) contain strictly valid (`is_valid: true`) episodes in both arms.

## Closing Update (Pairs 6–60, 2026-12-01 23:09 UTC)
- **Pair 33 (`c7c1e4c3`, `2026-12-01T13:47:58Z`, `A0-pkgfix3`, `run_slot=1`)**: HTTP `429` -> `STOP_429_BURST` (exit `9`, `win10_429=3`). Did NOT count as a valid episode. Resumed after full O3 (~5h 48m `gpt1` cooldown) under frozen Amendment 3 reduced (`46d7833`, `gpt1`-only, `MAX_RELAUNCHES=24`), after which **zero `429`s occurred across Pairs 33–60**.
- **Pair 53 (`0f84bef9`, `2026-12-01T22:14:32Z`, `A0-clean-H1`, `run_slot=1`)**: `STOP_INFRA_DEFECT` (exit `4`) triggered solely by `harness_dirty = true` during a 2-minute window when a parallel session committed `o3_full_361_pkgfix2` (`55aec62`, `4d95fc8`). Verified via `git diff 5d6b476..HEAD --stat`: **zero changes** to `arms.py`, `runners/`, `env/`, `core/`, `config.py`, or `h1_noharm_blockB_60/` (`arm_hash_ok=true`, `image_ok=true`). Sensitivity excluding Pair 53 (`n=105/106`) is reported in `H1_NOHARM_POOLED_AB_REPORT.md` (`+1.90 pp`, identical conclusion).
- **Final Block B validity**: **`60/60` valid pairs completed** (`0` invalid episodes counted as valid; `9` total `429`s: `4` `A0-pkgfix3`, `5` `A0-clean-H1`; `10/24` relaunches: `5` `A0-pkgfix3`, `5` `A0-clean-H1`; `cum_delta_fd = 0`).

## Operational Rule Added (2026-12-02 00:43 CET)
- **Strict worktree isolation during live runs**: Every active experimental run (starting with E1 `h1_e1_confirmation_55`) MUST execute from a **dedicated git worktree** pinned to its frozen commit. **No commits, edits, or staging operations** are permitted inside the active run worktree while the run is in progress; all parallel analyses and O3 runs execute in a separate worktree/checkout. Every episode is verified for `harness_dirty = false`.
