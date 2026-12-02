# Report Progressi Sperimentali (Novembre – 2 Dicembre 2026)

**Progetto:** Tesi su agenti computer-use (`gpt-6-astra`, `codex-cli 0.153.4`, OSWorld-Verified, 361 task) — **Destinatari:** Relatore e Kosuke.ai  
**Data:** 2 dicembre 2026 — **Stato:** Sola lettura; nessun esito di E1 letto o anticipato.  
**Legenda termini:** *coppia* = stesso task eseguito con due bracci (controllo `A0-pkgfix3` vs intervento) in ordine bilanciato `AB`/`BA`; *braccio* = configurazione dell'harness (istruzioni/contratto attorno al modello); *non-danno* (`no-harm`) = verifica che l'intervento non peggiori i task fuori bersaglio; *pp* = punti percentuali; **FATTO** = verificato nei file citati (`percorso [hash8/commit8]`); **INFERENZA** = deduzione o calcolo non esplicito nei file.

---

## 1. Sintesi
- **Cosa abbiamo mostrato (FATTI):** (1) baseline congelata `pkgfix2` a **70,86%** (`1.267/1.788` slot validi; sensibilità `70,94%` su `1.786`, `O2_MEASUREMENT_VALIDITY.md [3df25f7a]`); (2) il passaggio dallo stack Fase 1 alla replica ufficiale vale **+30,43 pp** su 46 task comuni (effetto combinato protocollo+infrastruttura, `O1_PHASE1_VS_REPLICATION_46.md [a5687b7d]`); (3) l'audit `null-agent` O3 rileva **7/361 (1,94%)** falsi accetti del valutatore e `27/27` task infattibili correttamente falliti (`O3_FULL_361_PKGFIX2_REPORT.md [0a5caaa5]`); (4) la regola di igiene `A0-clean-H1` (H1) azzera le violazioni di superficie strumenti (**13/38 -> 0/38**, `p = 0,0039`, `H1_REPORT.md [803d41cb]`) e supera il test di non-danno su 106 coppie fresche (**+1,89 pp**, margine `-10` pp, `H1_NOHARM_POOLED_AB_REPORT.md [abdf4a98]`).
- **Cosa NON abbiamo mostrato:** nessun miglioramento generale sul benchmark è dimostrato; H1 è un effetto di protocollo promettente, non una conclusione generale; `e1card2` è risultato non conclusivo (`PHASE1_REPORT.md [85389718]`); ARL v1 è stato scartato offline (`ARL_OFFLINE_AUDIT_REPORT.md [efb91234]`).
- **Cosa manca:** completamento e analisi cieca di E1 (55 coppie di conferma), seconda annotazione O4, chiusura entro il 10 dicembre e stesura finale della tesi.

---

## 2. Cronologia di novembre–dicembre 2026

| Data | Attività | Esito (FATTO) | Fonte |
| :--- | :--- | :--- | :--- |
| 05/11 | Stesura bozza capitoli tesi (cap. 1–6, 75 pp.; cap. 1–2 per revisione) | Bozza completa salvata; numeri congelati al 5/11 | `docs/thesis-completion-plan.md [14f31453]` |
| 12–24/11 | Replica baseline `pkgfix2` e congelamento dossier | `1.267/1.788` validi (**70,86%**); 17 slot invalidi; 125 tentativi extra | `O2_MEASUREMENT_VALIDITY.md [3df25f7a]` |
| 22–26/11 | Abbandono driver X22 (`STOP` attivo) e audit ARL offline (48 episodi) | X22 fermo a `0/1.944`; ARL **NO-GO** (`0/12` verify, `0/27` pilot) | `docs/recaps/2026-12-02.md [5e37a532]`; `ARL_OFFLINE_AUDIT_REPORT.md [efb91234]` |
| 26/11 | Gestione dati: esclusione risultati da git (`gitignore`) e registro 361 task | Risultati locali su disco esterno; 55 task E1 isolati | `git [41e7583]`, `git [a648eb7]` |
| 27/11 | Test meccanismo `e1card2` (34 coppie seriali, 0 `429`) | **INCONCLUSIVE**: `+1/20` su `os` indep. (`p = 1,0000`), `0/14` freschi | `PHASE1_REPORT.md [85389718]` |
| 27–30/11 | Test mirato H1 (`A0-clean-H1`) su 19 task con violazioni × 2 rip. (38 coppie) | Violazioni **13/38 -> 0/38** (`p = 0,0039`); successi `12/38 -> 20/38` (`p = 0,0625`) | `H1_REPORT.md [803d41cb]` |
| 30/11–01/12 | Blocco A non-danno (48 task freschi) + Emendamenti 1–2 | `46/48` coppie valide (`82,61%` vs `84,78%`, `+1/0` rec/reg, 0 violazioni) | `H1_NOHARM_POOLED_AB_REPORT.md [abdf4a98]`; `git [8be4016]`, `[a2e2395]` |
| 01/12 | Analisi offline O1 (46 task), O2 (validità) e bozza Metodo/Infra | O1 `+30,43` pp; O2 `ICC = 0,8189`; scadenza fissata al 10/12 | `O1_PHASE1_VS_REPLICATION_46.md [a5687b7d]`; `DRAFT_METHOD_AND_INFRASTRUCTURE.md [55efc809]` |
| 01–02/12 | Blocco B non-danno (60 task freschi) + Emendamento 3 (`gpt1`, cap 24) | `60/60` valide; pooled A+B `106/108` (**+1,89 pp**, non-danno confermato) | `H1_NOHARM_POOLED_AB_REPORT.md [abdf4a98]`; `git [46d7833]` |
| 01–02/12 | Audit O3 `null-agent` su 361 task (`pkgfix3c` 1/12; `pkgfix2` 2/12) | `7/361` falsi accetti (`1,94%`) su entrambe; accordo `357/361` (`98,89%`) | `O3_FULL_361_PKGFIX2_REPORT.md [0a5caaa5]`; `O3_PKGFIX2_VS_PKGFIX3C_COMPARISON.md [ceb86c47]` |
| 01–02/12 | Incidenti infra: burst `429`, DNS Daytona, `harness_dirty` (coppia 53), sandbox | Gestiti da stop/cooldown; `0/5` incidenti contati validi; cleanup verificato | `BLOCKB_INCIDENT_LOG.md [e3cff578]`; `O3_FULL_361_PKGFIX2_REPORT.md [0a5caaa5]` |
| 02/12 | E1 (55 coppie, worktree `0f2dd5d`) e manifesto SHA256 Toshiba-only | E1: coppia 28 FP `gold` in `type` aggiudicata simmetrica, ripresa 28–55 (esiti non letti); manifesto `36.612` file (`20,202 GiB`) | `ADJUDICATION_RULE_TYPE_BATCH.md [342bc968]`; `SHA256SUMS_TOSHIBA_ONLY_20261202.txt [c5c170f5]` |

---

## 3. Risultati chiave

| Domanda | Misura | Valore (IC 95% se presente) | Come leggerlo | Fonte |
| :--- | :--- | :--- | :--- | :--- |
| Quanto rende la baseline congelata? | Successo binario (`pkgfix2`) | **70,86%** (`1.267/1.788` snapshot); sensibilità **70,94%** (`1.267/1.786`) | Definizione primaria su tutti gli slot `VALIDO`; 2 slot `INCONCLUSIVE_ENVIRONMENT` esclusi in sensibilità | `O2_MEASUREMENT_VALIDITY.md [3df25f7a]` |
| Quanto pesa il salto da Fase 1 a replica? (O1) | Differenza media appaiata (46 task) | **+30,43 pp** (`41,30%` vs `71,74%`), IC `[+14,35; +46,09]` | Effetto combinato (VM, tool, budget 30->100, evaluator); non isolabile a un singolo fattore | `O1_PHASE1_VS_REPLICATION_46.md [a5687b7d]` |
| Quanto è affidabile la misura? (O2) | ICC $\hat{\rho}$, Best-of-5, credito parziale, effetti fissi | ICC **0,8189**; Best-of-5 **77,09%** (`+6,20` pp); parziale **73,33%** vs `70,94%` (`+2,39` pp, 60 run); account `<0,4` pp, orario `<0,9` pp | Alta correlazione intra-task limita i guadagni da campionamento; bias di account e fascia oraria trascurabili | `O2_MEASUREMENT_VALIDITY.md [3df25f7a]` |
| Il valutatore regala successi? (O3) | `null-agent` su 361 task (`pkgfix2` vs `pkgfix3c`) | **7/361 (1,94%)** falsi accetti; **27/27** infattibili `FAILURE`; **11** `EVAL_ERROR`; accordo `pkgfix2`/`pkgfix3c` **357/361 (98,89%)** | **INFERENZA:** impatto massimo sul punteggio baseline `~1,5` pp (6/7 falsi accetti hanno successi in baseline); 0 anomalie su infattibili | `O3_FULL_361_PKGFIX2_REPORT.md [0a5caaa5]`; `O3_PKGFIX2_VS_PKGFIX3C_COMPARISON.md [ceb86c47]` |
| H1 elimina le violazioni mirate? | Violazioni e successo (19 task × 2 = 38 coppie) | Violazioni **13/38 -> 0/38** (`-34,21` pp, `p = 0,0039`); successi **12/38 -> 20/38** (`+21,05` pp, IC `[+2,53; +39,57]`, `p = 0,0625`) | Endpoint primario confermato (100% riduzione); guadagno in successo formalmente **non conclusivo** (`p >= 0,05`) | `H1_REPORT.md [803d41cb]` |
| H1 danneggia i task normali? | Non-danno pooled A+B (106/108 coppie fresche) | `A0` **79,25%** (`84/106`) vs `H1` **81,13%** (`86/106`), **+1,89 pp**; Wald `[-2,63; +6,40]`, soglia `-10` pp; costo `-21,39%` | Non-inferiorità stabilita (limite inf. `-2,63` > `-10`); cancello E1 (`>= -5` pp) superato; 0 violazioni, 0 falsi `DONE` | `H1_NOHARM_POOLED_AB_REPORT.md [abdf4a98]` |

---

## 4. Decisioni e motivazioni

| Decisione | Motivazione | Alternativa scartata | Data | Fonte / Stato |
| :--- | :--- | :--- | :--- | :--- |
| Replicare prima di sperimentare | Fase 1 aveva 53,7% desktop neri e stack non pinnato (`+30,43` pp di scarto) | Sperimentare subito sullo stack Fase 1 | Nov 2026 | **FATTO** `O1_PHASE1_VS_REPLICATION_46.md [a5687b7d]` |
| Congelare baseline `pkgfix2` e hash | Impedire deriva di dati/immagini; separare `pkgfix2` da `pkgfix3` | Unire run di immagini diverse | 24/11 | **FATTO** `DRAFT_METHOD_AND_INFRASTRUCTURE.md [55efc809]` |
| Abbandonare driver X22 (`0/1.944`) | Scadenza ravvicinata e priorità a test mirati/seriali pre-registrati | Eseguire 1.944 run via supervisore X22 | 22/11 | **FATTO** (`STOP` deciso dall'utente, `2026-12-02.md [5e37a532]`); motivazione: **INFERENZA** |
| Audit ARL offline -> **NO-GO** | `0/12` stalli recuperabili in verify e `0/27` nel pilot; falsi allarmi su `SUCCESS` | Implementare e lanciare ARL online | 26/11 | **FATTO** `ARL_OFFLINE_AUDIT_REPORT.md [efb91234]` |
| Niente verificatore né specialisti | Tetto Best-of-5 `77,09%` (`+6,2` pp, ICC `0,82`); vincolo singolo modello/budget | Pipeline multi-modello o oracolo mid-run | Nov–01/12 | **FATTO** `O2_MEASUREMENT_VALIDITY.md [3df25f7a]`; `LEVERS_AND_LITERATURE.md [f3519b9c]` |
| Emendamenti 1–3 e regola worktree | Gestire FP lessicali in `type`, burst `429` (cap 12->24) e `harness_dirty` (coppia 53) | Modificare codice a caldo o invalidare run | 30/11–02/12 | **FATTO** `H1_NOHARM_POOLED_AB_REPORT.md [abdf4a98]`; `BLOCKB_INCIDENT_LOG.md [e3cff578]` |
| Stop sui `429` e tetto rilanci | Evitare loop di quota su rate-limit (`2` consec. o `>=3/10`; cooldown 60/120/300s) | Rilanci illimitati senza pausa | 01/12 | **FATTO** `git [a2e2395]`; `BLOCKB_INCIDENT_LOG.md [e3cff578]` |
| Task freschi per non-danno A+B | Evitare overfitting/leakage usando solo task non-E1, non-design, non-H1-19 | Riusare task di design o di E1 | 30/11–01/12 | **FATTO** `H1_NOHARM_POOLED_AB_REPORT.md [abdf4a98]` |
| Worktree dedicato per E1 (`0f2dd5d`) | Garantire `harness_dirty=false` mentre analisi/O3 girano altrove | Eseguire E1 nel checkout principale | 02/12 | **FATTO** `BLOCKB_INCIDENT_LOG.md [e3cff578]`; `git [0f2dd5d]` |
| Adjudicazione FP su E1 (coppia 28) | Token `gold` era trama IMDB in `type` batch (0 occorrenze altrove); simmetrico A0/H1 | Bloccare o scartare coppia 28 | 02/12 | **FATTO** `ADJUDICATION_RULE_TYPE_BATCH.md [342bc968]` |
| Dati solo-Toshiba e modifica backup | `osworld/results` esclusi da git (`20,202 GiB`); manifesto SHA256 garantisce integrità | Tracciare binari pesanti in git | 26/11–02/12 | **FATTO** `git [41e7583]`, `SHA256SUMS_TOSHIBA_ONLY_20261202.txt [c5c170f5]` |

---

## 5. Limiti e punti aperti

| Voce | Perché conta | Stato | Responsabile |
| :--- | :--- | :--- | :--- |
| **O4 (seconda annotazione)** | Verifica l'accordo inter-annotatore sulle etichette di errore/audit | Aperto (non documentato nei file consolidati) | Studente / Relatore (INFERENZA) |
| **E1 (55 coppie di conferma)** | Unico test confermativo cieco rimasto per H1 su split riservato | In corso (worktree `0f2dd5d`, ripreso da coppia 28; esiti non letti) | Studente |
| **Falsi rifiuti non misurati** | O3 (`null-agent`) misura solo i falsi accetti (`1,94%`), non i veri successi bocciati | Aperto (limite metodologico noto) | Studente (documentazione tesi) |
| **Deriva del modello** | `gpt-6-astra` è servito via API remota; possibili aggiornamenti silenti nel tempo | Non controllabile direttamente; mitigato da coppie seriali `AB`/`BA` | Limite strutturale |
| **Due strati dell'harness** | Separa effetto del contratto/prompt da quello di VM/infrastruttura (`pkgfix2` vs `pkgfix3`) | Documentato (mai fusi tra loro); O1 misura solo l'effetto congiunto | Studente |
| **Daytona contro AWS** | Differenze di latenza/ambiente rispetto all'infrastruttura AWS ufficiale non misurate | Non misurato (fuori budget/tempo) | Limite dichiarato in tesi |
| **Dati solo su Toshiba (`20,202 GiB`)** | `36.612` file di risultati non sono su git; rischio perdita senza doppia copia | Manifesto SHA256 committato (`e36a715`); copia fisica da presidiare | Studente |

---

## 6. Prossimi passi e scadenze
Fonte: `AMENDMENT_DEADLINE_20261210.md [4d1d3d3e]`.
- **Entro 10 dicembre ore 23:59 CET:** ultima run sperimentale autorizzata (chiusura E1; reset quota settimanale `gpt1` il 9 dicembre ore 05:45 CET).
- **11 dicembre:** analisi offline finali (inclusa apertura cieca di E1).
- **12 dicembre:** congelamento completo di repository e artefatti.
- **15–20 dicembre (finestra ufficiale 15–18/12, margine ~20/12):** sola scrittura della tesi, zero run sperimentali.

---

## 7. Cosa non è stato dimostrato
**Nessun miglioramento generale sulle prestazioni dell'agente su OSWorld-Verified è stato dimostrato: H1 mostra un effetto di protocollo promettente sulle violazioni mirate e non-danno sui task freschi, ma non costituisce una conclusione generale.**

---

### Dati richiesti non reperiti nel repository (sola lettura)
- **Stato live del processo E1 e conteggio esatto coppie valide oltre coppia 28:** non reperito (il worktree `agentic-qa-e1-wt` e `ps` non sono accessibili dalla sandbox in sola lettura; ultimo stato committato in `ADJUDICATION_RULE_TYPE_BATCH.md [342bc968]`: coppia 28 aggiudicata, ripresa `--start-pair 28 --end-pair 55`).
- **Dettaglio/data della modifica allo script di backup esterno (`thesis-backup.sh`):** non reperito nei file del repository (lo script risiede in `~/Thesis/backups/bin/`, fuori dal repo).
- **Dettaglio operativo di O4 (seconda annotazione):** non reperito nei file di `consolidation_20261126/`.
