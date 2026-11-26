# Experimental Harness Evaluation on OSWorld-Verified (Pilot and Screening)

This directory contains the frozen protocols, manifests, launchers, unit tests, and reproducible aggregation scripts for the controlled evaluation of `A0-pkgfix3`, `Spec-Anchor`, and `RO-ACI` on OSWorld-Verified (`gpt-6-astra`, `reasoning_effort=max`, `codex-cli 0.153.4`, Daytona VM image `ghcr.io/longobucco/osworld-ab@sha256:5d319f5fe0f6c8cfa9b5563a061fd373bac8280f35f11ccbbf39ac043b32533e`).

All frozen protocol files, addenda, launchers, and manifests from prior commits are preserved verbatim without modification.

## Verified Environment

- OS: macOS (Apple Silicon)
- Python: `3.11.15` (`.venv/bin/python`)
- Test runner: `pytest 9.1.1`
- Branch: `exp/pilot-3arms-prep`
- Evaluator pin: `xlang-ai/OSWorld@091f5ef1d5544bc74953c77875d5feb5bed30108`

## Directory Structure

- `docs/FINAL_REPORT.md` — Final reconciled experimental closure report (English).
- `docs/PROTOCOLS.md` — Summary and index of frozen protocols, addenda, and schedules with commit hashes and SHA256 digests.
- `docs/PROVENANCE_AI.md` — Provenance note documenting the role of AI assistance tools.
- `docs/summary_metrics.json` — Machine-generated aggregate metrics derived from frozen manifests.
- `generate_closure_tables.py` — Reproducible aggregation script reading only frozen JSONL manifests and sample manifests.
- `aggregate_pilot_48.py`, `aggregate_final_closure.py` — Phase-specific aggregation helpers.
- `archive/` — Frozen pilot Tranche 1/2 manifests, launchers, `SHA256SUMS.txt`, and `SHA256SUMS_ALL.txt`.
- `screening_block1_manifest.jsonl`, `screening_block2_manifest.jsonl`, `focused_screening_manifest.jsonl` — Frozen execution manifests for general and focused screening.
- `test_*.py` — Unit tests for arms, Daytona model-free verification, contamination gate, validity classification, and closure aggregation.

## Reproducing Tables and Tests

Run all commands from the repository root:

```bash
# 1. Verify SHA256 integrity of frozen artifacts
shasum -a 256 -c benchmarks/osworld/experiments/pilot_3arms/archive/SHA256SUMS.txt
shasum -a 256 -c benchmarks/osworld/experiments/pilot_3arms/archive/SHA256SUMS_ALL.txt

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

## Raw Artifacts Excluded from Git

Raw per-episode trajectories, screenshots, and Daytona logs (`benchmarks/osworld/results/`, ~14 GB) are excluded from version control. All aggregate metrics in `docs/summary_metrics.json` and `docs/FINAL_REPORT.md` are reproducible directly from the committed JSONL manifests.
