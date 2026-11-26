# Frozen Protocols and Artifact Provenance Index

All original protocol, addendum, schedule, sample, and launcher files remain unmodified in their committed state. Checksums are verified against `benchmarks/osworld/experiments/pilot_3arms/archive/SHA256SUMS_ALL.txt` and `archive/SHA256SUMS.txt`.

## Commit History (`exp/pilot-3arms-prep`)

| Commit | Scope |
| :--- | :--- |
| `e96c75f` | 3-arm pilot preparation (`arms.py`, `ro_aci.py`, `protocol_frozen.json`, unit tests) |
| `6e84e17` | Pilot Tranche 1 addendum and balanced 24-run schedule (`tranche1_addendum.json`, `tranche1_schedule.json`) |
| `46b4971` | Pilot Tranche 2 addendum and complementary 24-run schedule (`tranche2_addendum.json`, `tranche2_schedule.json`) |
| `bfb0bee` | General screening protocol, 297-task eligible manifest, 30-task sample, and Block 1 launcher |
| `5edee17` | Post-run `contamination_gate_v1` classifier, unit tests, and Block 1 safe resume addendum |
| `a2ee2e9` | General screening Block 2 launcher with `<24/30` coverage stop gate |
| `5c81601` | Focused screening 24-task margin sample (`14 mixed + 10 persistent_fail`), `focused_validity.py`, tests, and launcher |

## Key Frozen Artifacts

- Pilot base protocol: `benchmarks/osworld/experiments/pilot_3arms/protocol_frozen.json`
- Pilot Tranche 1/2 addenda and schedules: `tranche1_addendum.json`, `tranche1_schedule.json`, `tranche2_addendum.json`, `tranche2_schedule.json`
- Pilot execution manifests (archived copies with verified SHA256): `archive/tranche1_live_manifest.jsonl`, `archive/tranche2_live_manifest.jsonl`
- General screening protocol & addenda: `protocol_screening_frozen.json`, `screening_block1_addendum.json`, `screening_block1_resume_addendum.json`
- General screening population & sample: `eligible_population_297.json`, `screening_sample_30.json`
- General screening execution manifests: `screening_block1_manifest.jsonl`, `screening_block2_manifest.jsonl`
- Focused screening protocol, sample & manifest: `protocol_focused_screening_frozen.json`, `focused_screening_sample.json`, `focused_screening_manifest.jsonl`
- Full checksum manifest: `archive/SHA256SUMS_ALL.txt`
