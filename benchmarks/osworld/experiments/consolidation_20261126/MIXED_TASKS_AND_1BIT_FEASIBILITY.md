# Offline Audit: Baseline Mixed-Outcome Tasks and 1-Bit Post-`DONE` Feedback Feasibility

**Scope**: Strictly offline metadata and code audit (zero LLM runs, zero sandboxes, zero E1 trajectory inspection).

## 1. Mixed-Outcome Tasks in Frozen Baseline (`pkgfix2`, `0 < success < slot_validi`)
- **Total mixed-outcome tasks**: **`58`** of `361` (`16.1%` of benchmark):
  - **Non-E1 (`50` tasks)**: `used_for_design`: `19`, `used_for_evaluation`: `17`, `baseline_only` (fresh): `14`.
  - **E1 (`8` tasks)**: `partially_exposed_E1`: `8` (IDs withheld from trajectory inspection).
- **By application (`58` tasks)**: `chrome`: `19`, `libreoffice_impress`: `11`, `libreoffice_calc`: `10`, `os`: `5`, `gimp`: `5`, `libreoffice_writer`: `3`, `multiapps`: `2`, `vscode`: `2`, `vlc`: `1`.
- **Full list of `50` non-E1 mixed-outcome UUIDs**: Stored programmatically in `o1_o2_computed.json -> mixed_non_E1_ids`.

## 2. Feasibility of Returning a Single Bit of Correctness (`PASS`/`FAIL`) After `DONE`
Inspected `benchmarks/osworld/runners/gpt_astra.py` (lines `424–560`):
- **Architectural feasibility: YES (low engineering effort).**
  - `gpt_astra.py` already implements mid-episode Codex session resumption via `_bounce_cmd(meta["session_id"], workdir, controller_url, out, first_state.get("steps_used"))` (lines `433–443`) while the Daytona VM and `workdir` are still alive.
  - Before `shutil.rmtree(workdir)` and sandbox teardown, the runner can invoke the official evaluator `_score(...)` after the agent's first `DONE`; if `verdict == "FAILURE"` and `steps_used < MAX_STEPS`, resume the exact same `session_id` with a 1-bit message (`"Verification result: FAIL. Continue from the current desktop state within the remaining step budget."`), exposing zero evaluator code, score fractions, or failure reasons.
- **Two mandatory scientific & technical caveats**:
  1. **Protocol category**: Calling the official evaluator mid-episode is **forbidden under the official OSWorld closed-book single-rollout protocol** (it is oracle/verifier feedback and must be reported in a separate oracle-feedback category, never pooled with `A0` or prompt-only arms).
  2. **Evaluator side effects**: Some OSWorld evaluators run `postconfig` actions that mutate guest state (e.g., killing `gnome-terminal` or closing LibreOffice). Clean execution requires either restricting to read-only/idempotent evaluators or taking a pre-evaluation VM snapshot.
