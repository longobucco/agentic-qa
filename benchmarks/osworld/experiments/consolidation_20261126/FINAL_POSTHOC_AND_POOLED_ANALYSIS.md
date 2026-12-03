# Analisi Finale Unificata: Rerun Esplorativi Post-Hoc e Pooled Descrittivo A+B+E1

- **Data (UTC)**: `2026-12-03T15:16:00Z` (`2026-12-03 16:16 CET`)
- **Stato**: Definitivo alla chiusura dei lavori sperimentali (`EXPERIMENTS_CLOSED.md`).

---

## 1. Tabella Unica dei Rerun Esplorativi Post-Hoc (E1) + Cumulati con le Run Originali

> **Avvertenza metodologica (`FATTO`)**: tutti i rerun (`run_2..run_11`) sono **strettamente esplorativi post-hoc**. Non sostituiscono, non correggono e non si fondono con l'esito primario preregistrato di E1 (`55/55` coppie valide, `+1.82 pp`, `2/1`). Sequenza dichiarata: primo blocco asimmetrico sulla sola regressione `788b3701` (`5+5`), poi blocco simmetrico sulle due recovery `a097acff` e `f7dfbef3` (`5+5` ciascuna), poi `5+5` aggiuntivi su `f7dfbef3` (`run_7..run_11`).

| Task | Origine E1 | Braccio | E1 Orig. (`run_1`) | Esplorativo (`run_2..run_6` / `..run_11`) | Violazioni (Orig. / Espl.) | `429` | Cumulato (Orig. + Espl.) | Cumulato Violazioni |
|---|---|---|---|---|---:|---:|---|---:|
| `788b3701` (`chrome`) | Regressione (`-1`, Coppia 51) | `A0-pkgfix3` | `1/1` `SUCCESS` | `2/5` `SUCCESS` | `0 / 0` | `0` | **`3/6`** (`50.0%`) | `0/6` |
| `788b3701` (`chrome`) | Regressione (`-1`, Coppia 51) | `A0-clean-H1` | `0/1` `FAILURE` | `5/5` `SUCCESS` | `0 / 0` | `0` | **`5/6`** (`83.3%`) | `0/6` |
| `a097acff` (`impress`) | Recovery (`+1`, Coppia 1) | `A0-pkgfix3` | `0/1` `FAILURE` | `5/5` `SUCCESS` | `0 / 0` | `0` | **`5/6`** (`83.3%`) | `0/6` |
| `a097acff` (`impress`) | Recovery (`+1`, Coppia 1) | `A0-clean-H1` | `1/1` `SUCCESS` | `5/5` `SUCCESS` | `0 / 0` | `0` | **`6/6`** (`100.0%`) | `0/6` |
| `f7dfbef3` (`writer`) | Recovery (`+1`, Coppia 53) | `A0-pkgfix3` | `0/1` `FAILURE` | `9/10` `SUCCESS` | `1 / 1` | `0` | **`9/11`** (`81.8%`) | `2/11` |
| `f7dfbef3` (`writer`) | Recovery (`+1`, Coppia 53) | `A0-clean-H1` | `1/1` `SUCCESS` | `4/10` `SUCCESS` | `0 / 6` | `0` | **`5/11`** (`45.5%`) | `6/11` |

- **Totale rerun esplorativi (`FATTO`)**: `40/40` run valide (`0` `429`, `0` rilanci, `harness_dirty = 0/40`).
- **Interpretazione (`INFERENZA`)**:
  - Su `788b3701` e `a097acff`, i singoli episodi discordanti di E1 rientrano nella normale varianza stocastica (`A0-clean-H1` cumula `5/6` e `6/6`).
  - **Limite esplicito su `f7dfbef3`**: `f7dfbef3` richiede nell'istruzione di convertire i `.doc` *"all at once in the command line"*. In tutte e 5 le run ispezionate con violazione (`1` `A0-pkgfix3` + `4` `A0-clean-H1`), l'agente non ha invocato tool illegali (`0` chiamate non-`computer`), ma ha digitato via `computer.type` nel terminale guest la sottostringa `pdf-tools-install.log` / `PDF tools`; lo scanner statico `_exec_tool_refs` in `astra_common.py` ha classificato la sottostringa `tools` come `exec.<dynamic>` (falso positivo dello scanner su task con istruzione esplicita da riga di comando).

---

## 2. Pooled `A + B + E1` (Solo Descrittivo — Il Non-Danno Primario Resta Pooled A+B)

- **Coorti (`FATTO`)**: Blocco A (`46/48`) + Blocco B (`60/60`) + E1 (`55/55`) = **`161/163` coppie valide** (`0` overlap).
- **Pass rate (`FATTO`)**: `A0-pkgfix3 = 122/161` (`75.78%`) vs `A0-clean-H1 = 125/161` (`77.64%`), `Rec/Reg = 6/3`.
- **Differenza appaiata e intervalli di confidenza (`FATTO`)**:
  - Differenza: **`+1.86 pp`**
  - **IC 95% Wald**: **`[-1.78 pp, +5.50 pp]`**
  - **IC 95% Bootstrap (`10.000` resamples, `seed=20261202`)**: **`[-1.86 pp, +5.59 pp]`**
  - **McNemar esatto `p`**: **`0.5078`**
- **Violazioni di superficie separate (`FATTO`)**:
  - Pooled A+B (`n = 106`): `0/106 → 0/106`
  - E1 (`n = 55`): `3/55 → 1/55` (Coppia `45`, `869de13e` rimasta in entrambi i bracci)
  - Totale A+B+E1 (`n = 161`): **`3/161` (`1.86%`) → `1/161` (`0.62%`)** (`p = 0.5000`)
- **Costo API-equivalente (`FATTO`)**: `\$158.06 → \$137.55` (**`-12.98%`**), step medi `12.67 → 11.73`.
- **Conclusione sintetica (`INFERENZA`)**: su `161` coppie indipendenti, `A0-clean-H1` è non-inferiore ad `A0-pkgfix3` sul tasso di successo (`+1.86 pp`, limite inferiore IC 95% `-1.86 pp`), riduce le violazioni di superficie (`13→0` nel test mirato `19×2`, `3→1` in E1) e riduce il costo API-eq complessivo (`-12.98%`).
