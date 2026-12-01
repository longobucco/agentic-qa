# Draft: Experimental Method and Infrastructure (From Frozen Data)

*Draft text for the thesis methodology and infrastructure sections, grounded strictly in frozen manifests, pinned hashes, and verified counts.*

## 1. Benchmark, Model, and Pinned Execution Environment
All experiments evaluate `gpt-6-astra` (`reasoning_effort=max`, `codex-cli 0.153.4`) on **OSWorld-Verified** (`361` tasks, pinned upstream commit `xlang-ai/OSWorld@091f5ef1d5544bc74953c77875d5feb5bed30108`), using the single official `computer` MCP tool and a fixed `100`-step budget per episode.

Two guest VM images are strictly separated and never pooled:
- **Frozen baseline (`pkgfix2`)**: `ghcr.io/longobucco/osworld-ab@sha256:d44d8858...` (`1,788/1,805` valid slots, `70.86%` pass rate, `521` valid failures).
- **Fidelity-corrected image (`pkgfix3`)**: `ghcr.io/longobucco/osworld-ab@sha256:5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e`, which resolves guest-level defects (`G1` XDG config path, `G2` LibreOffice save) without altering the agent's prompt, tools, or evaluators.

Every candidate intervention is declared in `benchmarks/osworld/arms.py`, writes to its own isolated results tree via declared `config.SUFFIX_IMAGES` suffixes (`pkgfix3pilot`, `pkgfix3d`, `pkgfix3c`), and records its exact `arm_addendum_sha256`, `harness_commit`, `harness_dirty` flag, and image digest in `result.json`.

## 2. Exposure Governance and Pre-Registration Discipline
To prevent data leakage and post-hoc overfitting across the `361` tasks, a programmatic registry (`exposure_registry_361.csv`) partitions all tasks into mutually exclusive exposure classes: `used_for_design` (`50`), `used_for_evaluation` (`139`), `baseline_only` (`115`), `unexposed` (`2`), and `partially_exposed_E1` (`55`, reserved for confirmation with zero trajectory inspection).

Every confirmatory or screening experiment is pre-registered before launch with:
1. Frozen JSON protocol, deterministic pair schedule (`AB`/`BA` balanced), analysis script, and `SHA256SUMS` checksums;
2. Strict serial execution (`concurrency = 1`) in atomic pairs so any interruption leaves complete pairs;
3. Blinded mid-run checkpoints inspecting only infrastructure integrity, quota, sandbox cleanup, and the historically calibrated false-`DONE` rule ($\Delta_{\text{FD}} = \text{FD}(\text{arm}) - \text{FD}(A0)$);
4. Explicit mid-run protocol amendments (when required by false-positive lexical contamination hits or transient `429` limits) frozen with diffs and hashes **prior to reading any outcomes**.

## 3. Validity, Quota, and Resource Cleanup Infrastructure
- **Episode validity**: Classified deterministically by `focused_validity.py` (`AGENT_EVIDENCE` and `tool_surface_violation_official_failure` are valid; `EVAL_ERROR`, `ENVIRONMENT_ERROR`, and HTTP `429` are infrastructure invalidities eligible for pre-defined relaunch).
- **Quota governance**: All post-pilot runs execute on a single ChatGPT subscription account (`gpt1`, `plan: prolite`). Read-only `wham/usage` probes are logged before every `6`-pair block (`quota_register.jsonl`). `week_used=None` is never treated as unlimited (`primary_window.used_percent` is enforced as the 7-day window), with a hard pre-block stop at `used_pct + block_reserve > 77%` and explicit `quota_window_reset` logging across weekly resets.
- **Sandbox cleanup**: After every episode, the Daytona sandbox ID is verified `ABSENT_DELETED` via `daytona_sdk`, ensuring zero orphaned cloud VMs.
