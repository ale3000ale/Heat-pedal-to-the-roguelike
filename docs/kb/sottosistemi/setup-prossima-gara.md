# Preparazione della prossima gara: SETUP GARA → AVVIA GARA

Questa scheda è una **mappa delle fonti**, non un requisito approvato: non sostituisce
specifiche, codice, database o lo stato verificato del progetto. Ogni affermazione riporta la
fonte letta; ciò che non è stato verificato è indicato esplicitamente.

## Documenti canonici

- [Indice della knowledge base](../INDICE.md)
- [Specifiche di gioco](../../PROJECT_SPEC.md) — fonte autorevole delle regole.
- [Mappa del codice e regole di lavoro](../../PROJECT_NOTES.md)
- [Stato del progetto](../../PROJECT_STATUS.md)
- [ChangeLog](../../CHANGELOG.md) — versioni e date.

Non è stata trovata in `docs/` una specifica approvata dedicata a questo sottosistema: il
comportamento descritto sotto è evidenza da codice e test, non un requisito.

## Perimetro ed esclusioni

**Incluso:** estrazione di mappa, evento e meteo dalle pool del campionato (catalogo in
`backend/JSON/maps.json`, `events.json` e `meteo.json`), persistenza dei tre percorsi sul
campionato, segnale `championship.setup_changed`, pulsante `SETUP GARA` / `AVVIA GARA`, sezione
“PROSSIMA GARA”, annullamento del setup e consumo delle carte dalla pool alla prima
registrazione dei risultati o alla chiusura del campionato.

**Escluso:** regole interne della draft, creazione ed esecuzione della gara, regole dei mazzi
e delle carte, strumento di importazione immagini, eventi live non pertinenti, dati reali e
migrazioni eseguite.

## Aggiornamento del 24 novembre 2026

La sezione “PROSSIMA GARA” mostra anche i dati della mappa estratta, senza nuove colonne:
l'immagine conserva le dimensioni originali e, nella barra del nome, un mini tachimetro
`speedometer` contiene il numero di curve mentre un quadratino accanto contiene quello delle
caselle. Le miniature `backend/media/cards/generics/stress.webp` e
`backend/media/cards/generics/heat.webp` mostrano il conteggio al centro con `text-2xl`: su
telefono stanno a destra del nome, su desktop in una colonna assoluta più interna
(`sm:right-12`). Un conteggio non disponibile è reso con `—`.

I valori sono derivati a ogni lettura: `map_stats`
(`backend/app/services/championship/race_setup.py:58-88`) cerca in `backend/JSON/maps.json`
l'elemento il cui `image` coincide con il path della mappa estratta, normalizzando separatori e
maiuscole, e restituisce stress, heat, curve e caselle come interi non negativi. File
mancante/corrotto, mappa non trovata o valore non valido restituiscono `None`. I campi
`next_map_stress`, `next_map_heat`, `next_map_curve` e `next_map_caselle` sono nello schema
`backend/app/schemas/championship/championship.py:45-54` e vengono popolati in
`backend/app/api/championship/championships.py:56-68`.

Punti frontend correnti: helper in `frontend/src/lib/championship/next-race-setup.ts:24-34`,
tipo in `frontend/src/lib/types.ts:78-81`, valori derivati in
`frontend/src/routes/championships/[id]/+page.svelte:68-77` e layout in `:451-499`. Test
aggiornati: `backend/tests/test_championship_race_setup.py:70-71,96-124,153-154`,
`frontend/src/lib/championship/next-race-setup.spec.ts:31-41` e
`frontend/src/lib/championship/championship-live.spec.ts:65-66`.

Gli esiti già osservati prima degli ultimi ritocchi (9 test backend mirati, 938 test backend
completi con 1 warning e 14 subtest, check frontend senza errori, 723 test e build riuscita,
lint fermo su 19 file preesistenti) si riferiscono allo stato precedente. Curve/caselle, layout
responsive e numeri più grandi non sono ancora stati verificati: su indicazione dell'autore
test, Prettier, lint, build e `git diff --check` sono rinviati al merge. Nessuna migrazione,
dipendenza, modifica di `maps.json` o delle immagini, prova browser, CI od operazione VCS. Le
citazioni di riga delle sezioni storiche seguenti si riferiscono alla revisione
`21e17e637b43528d7320e88f0af5623db7158ee9` e non sono state riscritte.

## Effetti evento e carte sponsor iniziali (2 dicembre 2026)

Aggiornamento successivo; le sezioni seguenti restano riferite allo stato precedente.

- Valori della mappa: `race_map_stats` in
  `backend/app/services/championship/race_setup.py` combina `map_stats` con
  `event_effects`; `map_laps` legge `giri` da `maps.json`. I codici `H±N`, `St±N` e
  `lap±N` modificano stress, heat e giri, senza scendere sotto zero; una mappa non
  trovata lascia i valori a `None`. `hand±N` resta informativo. `next_map_laps` è nello
  schema `backend/app/schemas/championship/championship.py` e nel tipo
  `frontend/src/lib/types.ts`.
- Frontend: icona `lap` a freccia oraria in
  `frontend/src/lib/components/shared/racing-icon.svelte`, badge dei giri accanto a
  curve e caselle e tooltip “mappa + evento” su Heat, Stress e giri in
  `frontend/src/routes/championships/[id]/+page.svelte`.
- Carte sponsor: `event_sponsor_cards` legge il campo `sponsor` di `events.json`
  (intero non negativo, altrimenti 0). `backend/app/services/race/event_sponsors.py`
  (`deal_event_sponsor_cards`) estrae senza rimpiazzo dalla pool sponsor, aggiunge le
  copie all'inventario sponsor di ogni presente, crea righe `CardGift` con
  `counts_points=False` e eventi `card.gifted`. `ready_pilot` in
  `backend/app/services/draft/draft_completion.py` la chiama dopo `_stage_race` e
  prima di rimuovere la preparazione, nella stessa transazione: una pool insufficiente
  solleva `EventSponsorCardsError`, fa rollback di gara, READY, inventari e pool e
  l'API risponde 409.
- Punti e revisione: `suggested_sponsor_points` in
  `backend/app/services/race/races.py` e l'inventario di revisione in
  `backend/app/services/race/review_inventory.py` filtrano
  `CardGift.counts_points=True`; le carte evento non valgono punti sponsor e non sono
  contate come bonus del tasto S. Il popup esistente mostra le righe `CardGift` non
  viste, quindi i destinatari vedono anche le carte evento.
- Migrazione `f3b7d9e5a2c1`
  (`backend/alembic/versions/f3b7d9e5a2c1_carte_evento_senza_punti.py`) aggiunge
  `card_gift.counts_points` con default 1. Non è applicata al database reale in questa
  fase.
- Test: `backend/tests/test_championship_race_setup.py` per `giri`, `sponsor` e
  modificatori; `backend/tests/test_draft_completion.py` per distribuzione ai
  presenti, assenti esclusi, pool insufficiente con rollback e nessun punto;
  `backend/tests/test_draft_api.py` per la risposta 409 con la draft ancora aperta;
  `backend/tests/test_review_inventory.py` per l'esclusione del bonus. Verifiche
  osservate il 2 dicembre 2026: 43 test backend mirati sulle aree toccate, 962 test
  backend completi (4 warning, 14 subtest), `npm run check` senza errori, 729 test
  frontend e build riuscita. Non sono stati eseguiti lint completo, prova browser o
  migrazione sul database reale; nessuna operazione VCS.

## Meteo e carte Heat nella prossima gara (2 dicembre 2026)

Aggiornamento successivo; le sezioni seguenti restano riferite allo stato precedente.

- Catalogo e pool: `backend/JSON/meteo.json` contiene sei carte con `id`, `nome`, `image`,
  `heat`, `stress`, `heatDeck`, `heatTrash` ed `effect` (codice non interpretato). Sul
  campionato la pool è `meteo_pool_ids` (testo JSON nullable, come mappe ed eventi), il
  percorso estratto è `next_meteo_path` e il flag `meteo_single_use` (booleano non nullo,
  default `0`) è in `backend/app/db/models/championship.py`. Il meteo non ha blocco: l'API
  rifiuta `blocked` con 422; restano solo togli/reinserisci.
- Migrazione `e6a1c4d9b2f7`
  (`backend/alembic/versions/e6a1c4d9b2f7_pool_meteo.py`) aggiunge le tre colonne,
  inizializza `meteo_pool_ids` dagli ID di `meteo.json` e azzera `next_map_path` e
  `next_event_path` sui campionati esistenti, perché i setup preparati prima del meteo non
  hanno la carta. Applicata al database reale dopo backup verificato
  (`backend/heat.db.bak-20261202-203046`, 499712 byte, `integrity_check=ok`, SHA-256
  `48E0D6F4CDF48D2595DD6ED181542AD6439A3E5DA0CF0CF81E294B0B6B731C75`): versione
  `e6a1c4d9b2f7`, `integrity_check=ok`, tre campionati con pool `[1,2,3,4,5,6]`,
  `meteo_single_use=0` e setup azzerato. Il `downgrade` a `base` è stato provato su un
  database temporaneo e lascia solo `alembic_version`.
- Servizio `backend/app/services/championship/board_pools.py`: `meteo` fa parte di
  `POOL_KINDS`, `POOL_COLUMNS` e `CATALOG_FILES`; `initialize_pools` inizializza anche la
  pool meteo. `draw_card` non consuma. `consume_setup` toglie mappe ed eventi sempre e il
  meteo solo con `meteo_single_use` attivo. `set_single_use` attiva/disattiva il flag in
  lock SQLite: disattivandolo tutte le carte del catalogo tornano nella pool, attivandolo la
  pool resta com'è.
- Setup: `backend/app/services/championship/race_setup.py` estrae il meteo con
  `_draw_meteo`, che restituisce `None` senza errore se la pool è vuota o le immagini
  mancano; `cancel_next_race` azzera anche `next_meteo_path`. `meteo_stats` legge nome,
  modificatori e carte Heat spostate; `race_map_stats` applica `heat` e `stress` della carta
  e sottrae `heatDeck + heatTrash` dal totale Heat della mappa, senza scendere sotto zero.
  Il consumo alla prima registrazione dei risultati e alla chiusura del campionato azzera
  anche il percorso meteo (`backend/app/services/race/races.py`,
  `backend/app/services/championship/championships.py`).
- API: `GET /api/championships/{id}/board-pools/meteo` restituisce `single_use`;
  `PUT /api/championships/{id}/board-pools/meteo/single-use` con body `{enabled}` è solo
  admin e risponde 409 a campionato chiuso o lock occupato. Il dettaglio del campionato
  espone `next_meteo_path`, `next_meteo_name`, `next_meteo_heat`, `next_meteo_stress`,
  `next_meteo_heat_deck`, `next_meteo_heat_trash` in
  `backend/app/schemas/championship/championship.py` e
  `backend/app/api/championship/championships.py`.
- Frontend: pulsante “Pool meteo” in `championship-settings.svelte`; nel pannello
  `championship-board-pool-panel.svelte` lo switch “Monouso” (`role="switch"`,
  `aria-checked`) chiede conferma a ogni cambio con `ConfirmDialog` e non mostra il lucchetto
  per il meteo. Nella sezione “PROSSIMA GARA” la carta meteo sta sul bordo sinistro della
  mappa, centrata verticalmente, larga un quarto (area circa un sedicesimo) e tradotta
  dell'80% fuori; se manca compare un sole sbarrato (`weather_none`). Le miniature
  `heatDeck` e `heatTrash`, se maggiori di zero, stanno sotto il conteggio Heat e usano
  rispettivamente le icone `deck_import` e `trash_import` in `racing-icon.svelte`.
  Tipi e client in `frontend/src/lib/types.ts` e
  `frontend/src/lib/championship/board-pool-api.ts`.
- Test: nuovi casi in `backend/tests/test_championship_race_setup.py` (estrazione meteo e
  modificatori, pool vuota senza errore, persistenza senza monouso, consumo con monouso,
  ripristino disattivandolo, blocco rifiutato, permessi e campionato chiuso). Il seed del
  test di migrazione `backend/tests/test_card_gift_autoincrement.py` inserisce ora il
  campionato con SQL e le sole colonne presenti nella revisione precedente.
  `frontend/src/lib/championship/board-pool-api.spec.ts` copre il nuovo endpoint.
  Verifiche osservate il 2 dicembre 2026: 969 test backend completi (4 warning, 14 subtest),
  `npm run check` senza errori, 730 test frontend e build riuscita; `git diff --check` senza
  errori di spaziatura (solo avvisi LF/CRLF). Nessun test browser o lint completo.

## Pool di mappe ed eventi (24 novembre 2026)

- Modello: `backend/app/db/models/championship.py` — `map_pool_ids` ed `event_pool_ids`,
  testo JSON nullable; `NULL` significa pool mai inizializzata, `[]` pool esaurita.
- Migrazione `c1d5e9f3a7b2`
  (`backend/alembic/versions/c1d5e9f3a7b2_pool_mappe_eventi.py`): crea le colonne e
  inizializza i campionati esistenti con gli ID dei due JSON.
- Servizio `backend/app/services/championship/board_pools.py`: catalogo dai JSON,
  inizializzazione, estrazione, consumo e vista; la vista non scrive sul campionato.
- Creazione: `backend/app/services/championship/championships.py` chiama `initialize_pools`.
- Setup: `prepare_next_race` estrae dalle pool; `cancel_next_race` svuota i percorsi senza
  toccare le pool.
- Consumo: `backend/app/services/race/races.py` chiama `consume_setup` alla prima
  registrazione dei risultati, prima di azzerare i percorsi.
- API: `DELETE /api/championships/{id}/setup` per admin e giudici in
  `backend/app/api/championship/championships.py`; `GET /api/championships/{id}/board-pools/{kind}`
  per il solo admin in `backend/app/api/championship/board_pools.py`, registrato in
  `backend/app/main.py`.
- Frontend: helper `frontend/src/lib/championship/board-pool-api.ts`, pannello
  `frontend/src/lib/components/championship/championship-board-pool-panel.svelte`, sezione
  Pool in `championship-settings.svelte`, cestino in
  `frontend/src/routes/championships/[id]/+page.svelte`, icone `trash` e `deck_export` in
  `frontend/src/lib/components/shared/racing-icon.svelte`.
- Test: `backend/tests/test_championship_race_setup.py` (estrazione senza consumo, consumo
  ai risultati, annullamento, vista pool, creazione, campionato legacy) e
  `frontend/src/lib/championship/board-pool-api.spec.ts`.

## Blocco e controlli sulle carte delle pool (24 novembre 2026)

Aggiornamento successivo alla sezione precedente; le citazioni delle sezioni storiche restano
relative alla revisione indicata più avanti.

- Modello e migrazione: `backend/app/db/models/championship.py` aggiunge `map_blocked_ids` ed
  `event_blocked_ids` (testo JSON nullable, soli ID). La migrazione
  `d4f7a2c9e1b3` (`backend/alembic/versions/d4f7a2c9e1b3_blocco_carte_pool.py`) discende da
  `c1d5e9f3a7b2`, crea le due colonne e le inizializza a `[]` per i campionati esistenti.
  Applicata al database reale dopo backup verificato
  (`backend/heat.db.bak-2026-11-24-214451`, 499712 byte, `integrity_check=ok`, SHA-256
  `ad4205c8fc4137d3a20351aaa05d0a86d026b4b5df24679f7169daada596f4db`): versione
  `d4f7a2c9e1b3`, `integrity_check=ok`, tre campionati con entrambe le nuove colonne a `[]`.
- Servizio `backend/app/services/championship/board_pools.py`: `set_membership` espelle o
  reinserisce (riordinando secondo il catalogo e azzerando il blocco quando espelle),
  `set_blocked` blocca solo carte presenti in pool, `draw_card` esclude le carte bloccate e
  solleva `BoardPoolEmptyError` se tutte le rimaste sono bloccate. `update_card` fa una sola
  modifica per richiesta dentro lock SQLite, scrive l'evento `championship.setup_changed` e
  nega le modifiche a campionato chiuso; `pool_view` espone `blocked`.
- API: `PATCH /api/championships/{id}/board-pools/{kind}/cards/{card_id}` in
  `backend/app/api/championship/board_pools.py`, solo admin, con body `{in_pool}` oppure
  `{blocked}`: 403 senza permesso, 404 risorsa mancante, 409 stato/campionato chiuso/conflitto,
  422 body non valido. Il `GET` restituisce ora anche `blocked`.
- Frontend: `updateBoardPoolCard` in `frontend/src/lib/championship/board-pool-api.ts`,
  icone `deck_import`, `lock_open` e `lock_closed` in `racing-icon.svelte`, conferme via
  `ConfirmDialog` in `championship-board-pool-panel.svelte` per ogni azione. Nelle carte in
  pool e sbloccate appare l'icona di espulsione; fuori pool quella verde di reinserimento;
  in pool appaiono anche aprire/chiudere lucchetto. Se compare una sola icona sale in alto.
  La carta bloccata mostra un lucchetto nero semitrasparente grande al centro.
- Test: nuovi casi in `backend/tests/test_championship_race_setup.py` e
  `frontend/src/lib/championship/board-pool-api.spec.ts`. Verifiche osservate in questo
  worktree: 19 test mirati, 947 test backend completi con 1 warning e 14 subtest,
  `npm run check` senza errori, 725 test frontend, build riuscita, Prettier conforme sui
  quattro file toccati. Non esiste un test browser per posizione delle icone o click.

## Revisione e stato del worktree esaminati

- Revisione: `21e17e637b43528d7320e88f0af5623db7158ee9`
  (`feat: prepara la prossima gara con mappa ed evento`).
- Branch: `feat/0.9-mappe-eventi`, in tracking con `origin/feat/0.9-mappe-eventi`.
- Stato iniziale letto prima di questa scheda: nessuna modifica tracciata; solo le directory
  non tracciate `.agents/skills/codebase-knowledge-builder/` e `docs/kb/`; `git diff --check`
  senza output.
- Durante questa fase documentale vengono aggiunti la scheda e modificati `AGENTS.md`,
  `docs/kb/INDICE.md`, `docs/PROJECT_NOTES.md` e `docs/PROJECT_STATUS.md`.
- Non sono stati ri-eseguiti test, né avviati `setup`, `start` o migrazioni, né scritto sul
  database reale.

## Punti d'ingresso e flusso

### Frontend

- Stati di conferma separati per setup e avvio:
  `frontend/src/routes/championships/[id]/+page.svelte:40-41`.
- Nome, URL e disponibilità del setup derivati dai due percorsi:
  `frontend/src/routes/championships/[id]/+page.svelte:63-69`;
  helper `frontend/src/lib/championship/next-race-setup.ts:6-18`;
  tipi `frontend/src/lib/types.ts:75-76`.
- Il pulsante mostra `SETUP GARA` o `AVVIA GARA` e apre la conferma corrispondente:
  `frontend/src/routes/championships/[id]/+page.svelte:651-667`.
- Testi esatti delle due conferme: `Vuoi preparare la prossima gara?` e
  `Vuoi iniziare la gara?`: `frontend/src/routes/championships/[id]/+page.svelte:741-755`.
- La conferma di setup chiama `POST /championships/{id}/setup` e poi aggiorna la pagina:
  `frontend/src/routes/championships/[id]/+page.svelte:200-224`.
- La conferma di avvio apre la preparazione nel registro globale, senza creare direttamente
  una gara: `frontend/src/routes/championships/[id]/+page.svelte:226-265`.
- Sezione “PROSSIMA GARA” con mappa ed evento, visibile quando il setup è pronto e il
  campionato non è chiuso: `frontend/src/routes/championships/[id]/+page.svelte:414-466`.

### API

- Prefisso del router: `backend/app/main.py:69`.
- `POST /api/championships/{championship_id}/setup`, solo admin e giudice, con traduzione
  degli errori di dominio in 404/409/503:
  `backend/app/api/championship/championships.py:106-127`;
  dipendenza `JudgeUser`: `backend/app/api/deps.py:58-65`.
- I due percorsi sono esposti nel dettaglio del campionato:
  `backend/app/schemas/championship/championship.py:45-49`;
  populate in `backend/app/api/championship/championships.py:60-61`.

### Servizio e persistenza

- Cartelle, suffisso e funzione di scelta sostituibile nei test:
  `backend/app/services/championship/race_setup.py:16-19`, `:34-53`.
- Transazione protetta: lock SQLite, controlli su campionato chiuso, gara in corso, draft e
  setup già presente, scrittura dei percorsi, evento e commit; rollback su errore senza retry:
  `backend/app/services/championship/race_setup.py:56-96`.
- Colonne del modello: `backend/app/db/models/championship.py:46-47`.
- Migrazione `b8f4e2a1c7d9`, aggiunta e rimozione delle colonne:
  `backend/alembic/versions/b8f4e2a1c7d9_next_race_setup.py:5-20`.
- Pulizia dei percorsi alla chiusura del campionato:
  `backend/app/services/championship/championships.py:164-165`.
- Pulizia alla prima registrazione dei risultati di una gara:
  `backend/app/services/race/races.py:209-213`.

### Segnale live

- Tipo e validazione del segnale pubblico senza payload né piloti:
  `backend/app/schemas/core/events.py:6-11` e `:37-43`;
  `frontend/src/lib/events/event-types.ts:1-3`;
  `frontend/src/lib/events/event-validation.ts:55-59`.

## Test individuati (non eseguiti in questa fase)

- `backend/tests/test_championship_race_setup.py:53,74,84,101,115,129`: estrazione e
  pubblicazione, autorizzazioni, blocchi di gara/draft/campionato chiuso, assenza di immagini
  e pulizia dopo i risultati.
- `backend/tests/test_event_schemas.py:17-23`: segnale di setup pubblico e senza payload.
- `frontend/src/lib/championship/next-race-setup.spec.ts:4-25`: nome senza estensione,
  URL `/media` e valori nulli.
- `frontend/src/lib/events/event-validation.spec.ts:62-71`: rifiuto di piloti e payload sul
  segnale di setup.
- `frontend/src/lib/championship/championship-live.spec.ts:52-63`: snapshot con i due
  percorsi presenti nel tipo frontend.

Nessuno di questi test è stato eseguito durante la generazione della scheda. I conteggi e gli
esiti della fase precedente sono **riferiti, non ri-osservati**: non vengono qui dichiarati
come superati.

## Osservato, dedotto e non verificato

- **Osservato:** righe di codice e test citate sopra; testi delle due conferme; presenza dei
  due percorsi in modello, schema, migrazione e tipo frontend; validazione del segnale.
- **Dedotto dal codice:** il pulsante cambia funzione in base alla completezza dei due
  percorsi; il setup è pensato per una sola gara successiva alla volta; “AVVIA GARA” apre la
  preparazione, non la gara.
- **Non verificato in questa fase:** comportamento nel browser, contenuto attuale di
  `backend/media/board`, stato del database reale, esecuzione dei test, risultati CI e
  collaudo visivo dell'autore riportato nella fase precedente.

## Fonti da ricontrollare quando la funzionalità cambia

Rivalutare la scheda quando cambia una delle fonti pertinenti, non a ogni commit:

- `backend/app/services/championship/race_setup.py`, `backend/app/services/race/races.py`,
  `backend/app/services/race/event_sponsors.py`,
  `backend/app/services/race/review_inventory.py`,
  `backend/app/services/draft/draft_completion.py`,
  `backend/app/services/championship/championships.py`,
  `backend/app/services/championship/board_pools.py`.
- `backend/app/api/championship/championships.py`, `backend/app/api/championship/board_pools.py`,
  `backend/app/api/deps.py`, `backend/app/schemas/championship/championship.py`,
  `backend/app/schemas/core/events.py`.
- `backend/app/db/models/championship.py`,
  `backend/app/db/models/card_gift.py`,
  `backend/alembic/versions/b8f4e2a1c7d9_next_race_setup.py`,
  `backend/alembic/versions/c1d5e9f3a7b2_pool_mappe_eventi.py`,
  `backend/alembic/versions/d4f7a2c9e1b3_blocco_carte_pool.py`,
  `backend/alembic/versions/f3b7d9e5a2c1_carte_evento_senza_punti.py`,
  `backend/alembic/versions/e6a1c4d9b2f7_pool_meteo.py`.
- `frontend/src/routes/championships/[id]/+page.svelte`,
  `frontend/src/lib/championship/next-race-setup.ts`,
  `frontend/src/lib/championship/board-pool-api.ts`,
  `frontend/src/lib/components/championship/championship-board-pool-panel.svelte`,
  `frontend/src/lib/components/championship/championship-settings.svelte`,
  `frontend/src/lib/components/shared/racing-icon.svelte`,
  `frontend/src/lib/types.ts`,
  `frontend/src/lib/events/event-types.ts`, `frontend/src/lib/events/event-validation.ts`.
- I test elencati nella sezione precedente e i documenti canonici linkati all'inizio.
