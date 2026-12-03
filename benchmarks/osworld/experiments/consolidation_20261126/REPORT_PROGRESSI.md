# Report Avanzamento Sperimentale (`REPORT_PROGRESSI`)

- **Aggiornato al**: `2026-12-03 16:16 CET` (chiusura lavori sperimentali, `EXPERIMENTS_CLOSED.md`)
- **Branch locale**: `exp/arl-offline-audit` (solo commit locali, nessun push)
- **Stato O4**: **[O4: da completare]** — *O4 è in corso, non concluso* (`SHA256SUMS_O4_FROZEN.txt` `8/8 OK`, nessuna annotazione o apertura dei file sigillati).

---

## 1. Riepilogo Campagne Completate (`FATTO`)
1. **Fase 1 `e1card2` (`34/34` coppie)**: chiusa `INCONCLUSIVE` (`+5.0 pp`, `p=1.0000`).
2. **`A0-clean-H1` Test Mirato Violazioni (`19×2 = 38/38` coppie)**: violazioni **`13/38` (`34.21%`) → `0/38` (`0.00%`)**, `p = 0.0039` (`SIGNIFICANT`); successo `12/38 → 20/38` (`+21.05 pp`).
3. **Non-Danno Primario Pooled A + B (`106/108` coppie valide = `46/48` A + `60/60` B)**:
   - `A0-pkgfix3 = 84/106` (`79.25%`) vs `A0-clean-H1 = 86/106` (`81.13%`), `Rec/Reg = 4/2`, **`+1.89 pp`** (IC 95% Wald `[-2.63, +6.40 pp]`, Bootstrap `[-2.83, +6.60 pp]`, `p = 0.6875`).
   - Non-inferiorità preregistrata (`limite inf. IC 95% > -10 pp`): **STABILITA**; costo API-eq `-21.39%`.
4. **Conferma E1 (`55/55` coppie valide, worktree isolato `0f2dd5d`, report separato)**:
   - **Completo (incl. Coppia 28)**: `38/55` (`69.09%`) vs `39/55` (`70.91%`), `Rec/Reg = 2/1`, **`+1.82 pp`** (IC 95% Wald `[-4.34, +7.97 pp]`, `p = 1.0000`), violazioni `3 → 1` (`Coppia 45` `869de13e` residua), costo `-4.68%`.
   - **Escl. Coppia 28 (`54/54`)**: `38/54` (`70.37%`) vs `39/54` (`72.22%`), **`+1.85 pp`** (IC 95% Wald `[-4.42, +8.12 pp]`).
5. **Pooled A+B+E1 (solo descrittivo, `n = 161`)**: `122/161` (`75.78%`) vs `125/161` (`77.64%`), **`+1.86 pp`** (IC 95% Wald `[-1.78, +5.50 pp]`, Bootstrap `[-1.86, +5.59 pp]`, `p = 0.5078`), violazioni `3/161 → 1/161`, costo `-12.98%`.
6. **Rerun Esplorativi Post-Hoc E1 (`40/40` run, non sostituiscono E1)**:
   - Sequenza asimmetrica-poi-simmetrica dichiarata (`788b3701` `5+5` → `a097acff` + `f7dfbef3` `5+5` ciascuno → `f7dfbef3` extra `5+5`).
   - Cumulati (Orig. + Espl.): `788b3701` `3/6` vs `5/6`; `a097acff` `5/6` vs `6/6`; `f7dfbef3` `9/11` vs `5/11` (violazioni `2/11` vs `6/11`).
7. **Audit `O3` (`361/361` su `pkgfix3c` e `pkgfix2`)**: `342` `FAILURE`, `7` falsi positivi `SUCCESS`, `11` `EVAL_ERROR`, `1` `ENVIRONMENT_ERROR`, accordo `357/361` (`98.89%`).
8. **O1 / O2**: chiusi (`O1` `+30.43 pp` su `46` task Astra; `O2` misura/validità completa).
9. **O4 (Inter-Rater Reliability su `20` casi)**: **[O4: da completare]** *(O4 in corso, non concluso; in attesa della seconda annotazione).*

---

## 2. Deviazioni, Limiti e Trasparenza Dichiarata
- **Deviazione di cecità del Blocco A**: gli esiti del Blocco A (`46/48`) erano noti al momento della preregistrazione del Blocco B (`60` coppie), sebbene la decisione di estendere il non-danno fosse precedente alla lettura di A.
- **Emendamenti e regole di aggiudicazione**: Emendamento 1 (prosa in `type`), Emendamento 2 (`429` burst + cap `12`), Emendamento 3 ridotto (solo `gpt1`, cap `24` in Blocco B), regola permanente `type` batch (Coppia 28 E1 `"Confederate gold"` su entrambi i bracci, riportata con e senza Coppia 28).
- **Rerun asimmetrico-poi-simmetrici**: la prima ondata di rerun post-hoc ha riguardato la sola regressione (`788b3701`), poi bilanciata simmetricamente con `5+5` sulle due recovery (`a097acff`, `f7dfbef3`) e ulteriori `5+5` su `f7dfbef3`.
- **Limite `f7dfbef3` e falso positivo `_exec_tool_refs`**: sui task con istruzione esplicita da riga di comando (`f7dfbef3`), lo scanner statico `astra_common.py::_exec_tool_refs` classifica erroneamente la sottostringa `tools` dentro argomenti bash di `computer.type` (`pdf-tools-install.log`, `PDF tools`) come violazione `exec.<dynamic>` pur con `0` chiamate a tool non-`computer`.
- **Deviazione Drive / `56` file fuori esclusione**: il processo `rclone` PID `36637` (lanciato con `missing_toshiba_only_filtered.txt` prima della separazione di `rclone_exclude_151.txt`) è terminato alle `17:58:33 CET` con `20.219 / 20.219` file (`17.798 GiB`), caricando tutti e **`56/56`** i `conversation.jsonl` presenti nella lista di esclusione precauzionale (`45` al checkpoint intermedio, `56/56` al termine). La scansione completa di tutti e **`56/56`** i file su disco con 7 regex strette (`openai_sk`, `github_tok`, `google_aiza`, `daytona_dtn`, `aws_akia`, `jwt_eyj`, `priv_key`) ha dato **`0` hit**. Verifica finale post-upload: `rclone check --one-way` = **`20.219 matching files, 0 differences found`**; `rclone dedupe --dedupe-mode list` = **`0` duplicati**.
