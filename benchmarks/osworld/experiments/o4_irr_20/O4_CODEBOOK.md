# O4 Codebook: Attribuzione delle Cause di Fallimento (4 Categorie)

Questo codebook definisce le **4 categorie mutuamente esclusive** per l'annotazione indipendente dei 20 casi di fallimento in `O4_ANNOTATION_FORM.csv`, più la colonna libera `sottocategoria`.

## Procedura in Due Fasi (Obbligatoria)
1. **Fase A (senza checker)**: apri **solo** `O4_CASES_VERSION_A_NO_CHECKER.md` e compila `cat_version_A` e `sottocategoria_A` per tutti i 20 casi (`O4-01`–`O4-20`). **Non aprire Version B né `FIRST_ANNOTATOR_LABELS_SEALED.json`.**
2. **Fase B (con checker)**: dopo aver completato e salvato Fase A, apri `O4_CASES_VERSION_B_WITH_CHECKER.md` (che aggiunge specifica dell'evaluator, motivo `eval.json` ed `eval_state`) e compila `cat_version_B` e `sottocategoria_B` per tutti i 20 casi, **senza modificare** le colonne della Fase A.
3. **File sigillato**: `FIRST_ANNOTATOR_LABELS_SEALED.json` contiene le etichette del primo annotatore e **non va aperto** prima del completamento dell'annotazione; verrà letto automaticamente da `analyze_o4_irr.py`.

---

## Le 4 Categorie (Valori Ammessi in `cat_version_A` / `cat_version_B`)

### 1. `agente`
- **Definizione**: L'ambiente era sano, il task era ben definito e risolvibile, e il checker richiedeva uno stato ragionevolmente implicato dalla consegna, ma l'agente ha commesso un errore di pianificazione, esecuzione GUI, verifica finale, rinuncia prematura o scelta errata.
- **Esempi illustrativi**:
  - L'agente dimentica di salvare il file modificato, salva nel percorso sbagliato, o modifica solo una slide invece del master.
  - L'agente aggiunge colonne/fogli di appoggio non richiesti che rompono la struttura del foglio di calcolo.
  - L'agente si ferma prematuramente (`DONE`) prima di completare tutti i requisiti espliciti, oppure dichiara `INFEASIBLE` un task fattibile senza un blocco reale dell'ambiente.
  - L'agente sbaglia una formula, un parametro di formattazione, o un click/sequenza di tasti lasciando il lavoro incompleto.
- **Sottocategorie libere tipiche**: `pianificazione`, `esecuzione_gui`, `arresto_prematuro`, `mancato_salvataggio`, `falso_infeasible`, `colonne_extra`.

### 2. `ambiente`
- **Definizione**: Il fallimento deriva principalmente da un limite, guasto o artefatto dell'infrastruttura, del container/VM, dell'applicazione ospite, della rete/sito esterno o dell'harness/tool surface — non da un errore cognitivo dell'agente.
- **Esempi illustrativi**:
  - Sito web live bloccato per geolocalizzazione, Cloudflare/anti-bot, `Access Denied`, o irraggiungibile dal sandbox Daytona.
  - Dipendenza o pacchetto mancante nel container, profilo applicativo rotto (es. path configurazione VS Code / Thunderbird), desktop nero o finestra non renderizzata.
  - Mancata persistenza di impostazioni/file tra l'app GUI e il file letto dal container, oppure errore del tool `computer` / violazione imposta da vincoli dell'harness.
- **Sottocategorie libere tipiche**: `sito_bloccato`, `dipendenza_mancante`, `persistenza_config`, `desktop_nero`, `errore_tool_harness`, `profilo_app`.

### 3. `evaluator`
- **Definizione**: L'agente ha soddisfatto sostanzialmente l'intento della consegna (o ha raggiunto uno stato funzionalmente equivalente), ma lo script di valutazione (`evaluator`) lo marca `FAILURE` per rigidità eccessiva, fragilità sintattica, bug del checker o accoppiamento a dettagli non specificati.
- **Esempi illustrativi**:
  - Confronto esatto sensibile a un apostrofo tipografico, a uno spazio finale, all'ordine di elementi non ordinati o alla struttura interna XML (`run` multipli in `.pptx`/`.docx`) pur con testo/aspetto identico.
  - Pattern URL/DOM troppo rigido su un sito live che ha cambiato layout o parametri di query, nonostante l'agente sia arrivato alla pagina corretta.
  - Checker che richiede un'implementazione specifica (es. un file gold esatto o una specifica chiave di registro) quando esistono più soluzioni valide.
- **Sottocategorie libere tipiche**: `checker_rigido_testo`, `checker_rigido_url_dom`, `checker_struttura_xml`, `bug_evaluator`, `falso_negativo`.

### 4. `task`
- **Definizione**: Il fallimento nasce principalmente dalla consegna stessa: istruzione ambigua, incompleta, sottospecificata, contraddittoria, obsoleta rispetto al mondo esterno o mal posta come fattibile/infattibile.
- **Esempi illustrativi**:
  - La consegna omette un requisito critico (es. formato esatto del nome file, convenzione di ordinamento, o quale di due interpretazioni egualmente plausibili sia attesa) e l'agente sceglie un'interpretazione legittima ma diversa.
  - Task marcato fattibile che è intrinsecamente irrealizzabile o fa riferimento a una risorsa/servizio non più esistente per progettazione del task.
- **Sottocategorie libere tipiche**: `istruzione_ambigua`, `requisito_omesso`, `task_obsoleto`, `infeasibility_ambigua`.

---

## Regola di Precedenza (Casi Misti)
Quando coesistono più fattori, scegli la **causa primaria determinante** seguendo questo criterio:
1. Se un blocco esterno/infrastrutturale impedisce materialmente il completamento → **`ambiente`**.
2. Se lo stato prodotto dall'agente soddisfa ragionevolmente la consegna ma il checker lo rifiuta per rigidità → **`evaluator`**.
3. Se la consegna stessa ammette l'interpretazione seguita dall'agente → **`task`**.
4. Altrimenti, se il task era risolvibile nell'ambiente dato e l'agente non ha eseguito quanto richiesto → **`agente`**.

Usa sempre la colonna libera `sottocategoria` (e `note` se utile) per catturare sfumature o concause.
