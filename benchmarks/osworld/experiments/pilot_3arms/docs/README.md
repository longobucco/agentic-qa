# Experimental Harness Evaluation on OSWorld-Verified (Pilot and Screening)

This directory contains the frozen protocols, manifests, launchers, unit tests, Daytona model-free probe outputs, and reproducible aggregation scripts for the controlled evaluation of `A0-pkgfix3`, `Spec-Anchor`, and `RO-ACI` on OSWorld-Verified (`gpt-6-astra`, `reasoning_effort=max`, `codex-cli 0.153.4`, Daytona VM image `ghcr.io/longobucco/osworld-ab@sha256:5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e`).

All frozen protocol files, addenda, launchers, and manifests from prior commits are preserved verbatim without modification.

## Verified Environment

- OS: macOS (Apple Silicon)
- Python: `3.11.15` (`.venv/bin/python`)
- Test runner: `pytest 9.1.1`
- Branch: `exp/pilot-3arms-prep`
- Evaluator pin: `xlang-ai/OSWorld@091f5ef1d5544bc74953c77875d5feb5bed30108`

## Directory Structure

- `docs/FINAL_REPORT.md` — Final reconciled experimental closure report (English).
- `docs/PROTOCOLS.md` — Summary and index of frozen protocols, addenda, and schedules with commit hashes.
- `docs/PROVENANCE_AI.md` — Provenance note documenting AI tool roles and pending human review status.
- `docs/summary_metrics.json` — Machine-generated aggregate metrics derived from frozen manifests.
- `daytona_probe_out/` — Model-free Daytona verification report (`daytona_nomodel_report.json`) and LibreOffice save-dialog screenshots (`pkgfix2_office_after_ctrls.png`, `pkgfix3_office_after_ctrls.png`).
- `generate_closure_tables.py` — Reproducible aggregation script reading only frozen JSONL manifests and sample manifests.
- `archive/` — Frozen pilot Tranche 1/2 manifests, launchers, `SHA256SUMS.txt`, `SHA256SUMS_ALL.txt`, and `SHA256SUMS_TRACKED.txt` (clean-clone verifiable).
- `screening_block1_manifest.jsonl`, `screening_block2_manifest.jsonl`, `focused_screening_manifest.jsonl` — Frozen execution manifests for general and focused screening.

## Reproducing Tables, Checksums, and Tests

Run all commands from the repository root:

```bash
# 1. Verify SHA256 integrity on a clean clone (tracked files only)
shasum -a 256 -c benchmarks/osworld/experiments/pilot_3arms/archive/SHA256SUMS.txt
shasum -a 256 -c benchmarks/osworld/experiments/pilot_3arms/archive/SHA256SUMS_TRACKED.txt

# 2. Regenerate summary_metrics.json from frozen manifests
PYTHONPATH=. .venv/bin/python benchmarks/osworld/experiments/pilot_3arms/generate_closure_tables.py

# 3. Run unit and regression test suite
PYTHONPATH=. .venv/bin/pytest \
  benchmarks/osworld/experiments/pilot_3arms/test_contamination_gate.py \
  benchmarks/osworld/experiments/pilot_3arms/test_focused_screening_validity.py \
  benchmarks/osworld/experiments/pilot_3arms/test_generate_closure_tables.py \
  benchmarks/osworld/experiments/pilot_3arms/test_pilot_3arms.py \
  benchmarks/osworld/experiments/pilot_3arms/test_verify_daytona_nomodel.py -v
```

### Known Test Note (`test_pilot_3arms.py`)

Running the full 5-file test suite above yields **21 passed, 1 failed**. The single failure is in frozen test `test_pilot_3arms.py:209` (`test_ro_aci_blocks_daytona_tmp_files_and_protocol_uuids_are_valid_and_disjoint_from_confirmation`), which reads `benchmarks/osworld/campaign_analysis/dossier_neon_20261124/campioni/insieme_conferma.json`; that dossier directory was later relocated to `docs/campaign_analysis/dossier_neon_20261124/campioni/insieme_conferma.json`. Because `test_pilot_3arms.py` is frozen in `SHA256SUMS_TRACKED.txt`, it is intentionally left unmodified. All 16 tests independent of that relocated path pass (`16/16`).

## Raw Artifacts Location (Excluded from Git)

Raw per-episode trajectories, screenshots, rollout JSONLs, and Daytona logs reside locally outside Git under `benchmarks/osworld/results/` (~14 GB):
- Pilot & screening control (`A0-pkgfix3`): `benchmarks/osworld/results/agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_official/`
- `Spec-Anchor`: `benchmarks/osworld/results/agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_specanchor_official/`
- `RO-ACI`: `benchmarks/osworld/results/agent_computer_gpt6astra_max_codex01534_pkgfix3pilot_roaci_official/`
- Historical `pkgfix2` baseline snapshot: `benchmarks/osworld/results/_baseline_astra_new/snapshot_finale_20261124T200719Z/`
