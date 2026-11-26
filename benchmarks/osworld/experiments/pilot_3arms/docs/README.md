# Experimental Harness Evaluation on OSWorld-Verified (Pilot and Screening)

This directory contains the frozen protocols, manifests, launchers, unit tests, Daytona model-free probe outputs, reproducible aggregation scripts, and thesis assets for the controlled evaluation of `A0-pkgfix3`, `Spec-Anchor`, and `RO-ACI` on OSWorld-Verified.

All frozen protocol files, addenda, launchers, and manifests from prior commits are preserved verbatim without modification.

## Verified Environment

- OS: macOS (Apple Silicon)
- Python: `3.11.15` (`.venv/bin/python`)
- Test runner: `pytest 9.1.1`
- Plotting: `matplotlib` (Agg backend)
- Branch: `exp/pilot-3arms-prep`
- Evaluator pin: `xlang-ai/OSWorld@091f5ef1d5544bc74953c77875d5feb5bed30108`

## Directory Structure

- `docs/FINAL_REPORT.md` — Final reconciled experimental closure report.
- `docs/PROTOCOLS.md` — Index of frozen protocols, addenda, and schedules with commit hashes.
- `docs/PROVENANCE_AI.md` — Draft AI assistance provenance note (pending human author review).
- `docs/summary_metrics.json` — Machine-generated aggregate metrics derived from frozen manifests.
- `docs/thesis_assets/` — CSV/LaTeX tables (`phases_summary`, `paired_outcomes`, `costs_summary`) and figures (`fig_paired_outcomes.png`, `fig_focused_reweighted.png`).
- `daytona_probe_out/` — Model-free Daytona verification report and screenshots.
- `generate_closure_tables.py`, `generate_thesis_assets.py` — Reproducible metric and thesis-asset generators.
- `backup_raw_results.py` — Offline inventory and tar.gz backup utility for raw results (requires explicit `--dest`).
- `archive/` — Frozen pilot manifests, launchers, `SHA256SUMS.txt`, `SHA256SUMS_ALL.txt`, and clean-clone `SHA256SUMS_TRACKED.txt`.
- `test_*.py` — Unit and documentation consistency tests.

## Reproducing Tables, Figures, Checksums, and Tests

Run all commands from the repository root:

```bash
# 1. Verify SHA256 integrity on a clean clone (tracked files only)
shasum -a 256 -c benchmarks/osworld/experiments/pilot_3arms/archive/SHA256SUMS.txt
shasum -a 256 -c benchmarks/osworld/experiments/pilot_3arms/archive/SHA256SUMS_TRACKED.txt

# 2. Regenerate summary_metrics.json and thesis assets from frozen manifests
PYTHONPATH=. .venv/bin/python benchmarks/osworld/experiments/pilot_3arms/generate_closure_tables.py
PYTHONPATH=. .venv/bin/python benchmarks/osworld/experiments/pilot_3arms/generate_thesis_assets.py

# 3. Run unit and documentation consistency test suite
PYTHONPATH=. .venv/bin/pytest \
  benchmarks/osworld/experiments/pilot_3arms/test_contamination_gate.py \
  benchmarks/osworld/experiments/pilot_3arms/test_docs_consistency.py \
  benchmarks/osworld/experiments/pilot_3arms/test_focused_screening_validity.py \
  benchmarks/osworld/experiments/pilot_3arms/test_generate_closure_tables.py \
  benchmarks/osworld/experiments/pilot_3arms/test_pilot_3arms.py \
  benchmarks/osworld/experiments/pilot_3arms/test_verify_daytona_nomodel.py -v
```

### Known Test Note (`test_pilot_3arms.py`)

Running the full 6-file test suite yields **1 known failure** in frozen test `test_pilot_3arms.py:208-209` (`test_ro_aci_blocks_daytona_tmp_files_and_protocol_uuids_are_valid_and_disjoint_from_confirmation`). That test reads two untracked local dataset files: `benchmarks/osworld/data/osworld_verified.jsonl` (line 208, absent on a clean clone) and `benchmarks/osworld/campaign_analysis/dossier_neon_20261124/campioni/insieme_conferma.json` (line 209, relocated locally to `docs/campaign_analysis/dossier_neon_20261124/campioni/insieme_conferma.json` and untracked in Git). Consequently, the test raises `FileNotFoundError` at line 209 on the local workspace and at line 208 on a clean clone. Because `test_pilot_3arms.py` is frozen in `SHA256SUMS_TRACKED.txt`, it is intentionally left unmodified. All other tests (`23/24`) pass.

## Raw Results Location and Offline Backup

Raw per-episode trajectories, screenshots, rollout JSONLs, and Daytona logs reside locally outside Git under `benchmarks/osworld/results/`. Total directory size is ~14 GB because it also includes prior campaign archives (`protocol361img3_official` ~12 GB and `_baseline_astra_new` ~427 MB, archived separately).

For **this study** (smoke, 3-arm pilot, general screening, and focused screening), all episodes referenced in the execution manifests reside in the three `pkgfix3pilot` directories (~1.93 GB total):
- `benchmarks/osworld/results/agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_official/` (~778 MB)
- `benchmarks/osworld/results/agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_specanchor_official/` (~900 MB)
- `benchmarks/osworld/results/agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_roaci_official/` (~254 MB)

The model-free Daytona probe outputs (`daytona_probe_out/`, ~156 KB) are already committed in Git (`2255dd3`). The backup script `backup_raw_results.py` covers all three `pkgfix3pilot` directories above (~1.93 GB):

To generate a file-size/SHA256 inventory or create a compressed backup archive once a destination directory is confirmed:

```bash
PYTHONPATH=. .venv/bin/python benchmarks/osworld/experiments/pilot_3arms/backup_raw_results.py \
  --inventory-out /path/to/pkgfix3pilot_raw_inventory.tsv \
  --dest /path/to/backup_dir
```
