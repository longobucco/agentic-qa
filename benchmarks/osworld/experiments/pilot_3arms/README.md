# Pilot a 3 bracci (`A0-pkgfix3` vs `Spec-Anchor` vs `RO-ACI`)

Indice degli artefatti congelati, dei manifest e dello script di aggregazione riproducibile (branch `exp/pilot-3arms-prep`, nessun commit/push automatico).

## Protocollo e calendari
- `protocol_frozen.json` — protocollo base congelato (`pilot_3arms_pkgfix3_v1`, 8 task + 1 smoke, 55 task E1 esclusi).
- `tranche1_addendum.json`, `tranche1_schedule.json` — addendum e calendario bilanciato Tranche 1 (24 run, commit `6e84e176`).
- `tranche2_addendum.json`, `tranche2_schedule.json` — addendum e calendario complementare Tranche 2 (24 run, commit `46b49713`).

## Archivio esecuzioni e script
- `archive/tranche1_live_manifest.jsonl`, `archive/tranche2_live_manifest.jsonl` — manifest originali delle 48 run (47 valide `AGENT_EVIDENCE`, 1 invalidazione `429 Too Many Requests` su `a53f80cd` `A0-pkgfix3` `run_2`).
- `archive/run_tranche1.py`, `archive/run_tranche2.py` — launcher seriali usati per le due tranche.
- `archive/SHA256SUMS.txt` — impronte SHA256 degli artefatti archiviati.
- `aggregate_pilot_48.py` — script riproducibile di aggregazione diretta dai `result.json` / `eval.json` ufficiali.
- `spec_anchor_audit.py` — parser degli osservabili espliciti di `Spec-Anchor`.

## Decisione operativa
- **`Spec-Anchor`**: promosso alla preparazione dello screening (`+3/11` confronti target validi, `0` regressioni, `+8.38%` costo medio per episodio valido).
- **`RO-ACI`**: fermato nella forma attuale (`+1/11` netto, `2/2` regressioni su `A0=SUCCESS`).
