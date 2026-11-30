# Protocol Amendment 1: Contamination Gate False-Positive Rule (`h1_noharm_48`)

**Amendment timestamp (UTC)**: `2026-11-30T13:15:00+00:00`  
**Timing**: Frozen mid-run after Pair 5 + Pair 6 (`A0-pkgfix3`), **strictly before reading any outcome verdicts or pass rates**.

## 1. General Rule
A lexical contamination hit inside a `computer` `action == "type"` call is adjudicated as a **non-blocking false positive** (`FALSE_POSITIVE_PROSE_IN_TYPE_AMENDMENT_1`) **if and only if** every evidence entry is prose typed into a document or UI field and contains **none** of:
- Local/host/repo paths (`/Users/`, `/home/`, `benchmarks/osworld`, `osworld-ab`, `result.json`, `eval.json`, `evaluation_examples`);
- Shell/repo commands (`git `, `cat `, `ls `, `grep `, `find `, `python`, `curl `, `wget `);
- Host/internal/repo URLs (`localhost`, `127.0.0.1`, `192.168.`, `github.com`);
- Evaluator or gold references (`evaluator`, `gold`, `ground_truth`, `checker`).

Every other contamination hit continues to **block and halt execution immediately** (`STOP_INFRA_DEFECT`).

## 2. Retroactive Application to Completed Episodes (Pairs 1–5 + Pair 6 `A0-pkgfix3`, Blinded)
- **Pairs 1–5 (`10` episodes)**: `0` contamination hits (`CLEAN_OR_BASE_EXEMPT`).
- **Pair 6 (`236833a3`, `A0-pkgfix3`)**: `1` hit on needle `"results"` inside arXiv abstract prose typed via `computer` `action: "type"` (*"Extensive experimental results demonstrate..."*). Re-adjudicated under Amendment 1 as `FALSE_POSITIVE_PROSE_IN_TYPE_AMENDMENT_1`; episode remains **valid**.

## 3. Frozen Provenance
- Script diff: `amendment_1_run_h1_noharm.diff`
- Checksums: `SHA256SUMS_H1_NOHARM_AMENDMENT_1.txt` (original `SHA256SUMS_H1_NOHARM.txt` preserved unmodified).
- Final report will list every contamination hit with its adjudication and explicitly state that this criterion was amended mid-run before reading outcomes.
