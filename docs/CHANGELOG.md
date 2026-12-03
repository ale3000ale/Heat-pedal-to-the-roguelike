# Changelog

Le versioni seguono `major.minor.patch` e ogni voce corrisponde a un tag annotato `vX.Y.Z` su `main`. La data indica il giorno di rilascio e non fa parte del numero di versione. Le versioni precedenti usavano lo schema `Beta M.m.DDMMYYYY`; la cronologia dettagliata resta in `docs/HISTORY.md`.

## 0.9.0 — 2026-12-04

### Aggiunto

- Pool di mappe ed eventi per campionato: la prossima gara viene estratta dalle pool, con blocco e gestione delle carte già uscite.
- Pool meteo nel setup della prossima gara, con impostazione monouso e carte meteo generiche.
- Pannello PROSSIMA GARA con i dati di mappa, evento e meteo estratti: curve, caselle, giri, carte Stress e Heat e gli effetti delle carte.
- Effetti delle carte evento applicati al setup e distribuzione delle carte sponsor ai piloti.
- Punto sponsor automatico proposto in gara per ogni carta giocata con il tasto S.
- Draft della prima gara a quattro scelte.
- Strumento web per la gestione di media e JSON di mappe, eventi e meteo, in sostituzione dell'import CLI.
- QR di accesso al sito nel menu, per aprire il campionato dallo telefono.
- Impostazioni dell'oro per gara, col pannello collassabile.

### Migliorato

- Grafica della prossima gara: segnalini di meteo, Stress e Heat allineati ai bordi reali della mappa con sovrapposizione del 20%, carta meteo più grande e layout corretto anche su schermi stretti.

### Documentazione

- Knowledge base in `docs/kb/`, con indice e schede di sottosistemi e flussi.

## 0.8.1 — 2026-11-18

### Corretto

- Le voci di navigazione usano `resolve()` di `$app/paths`, come richiesto dalla regola `svelte/no-navigation-without-resolve`.
- Il test del QR non richiede più `qrcode` installato: la suite di `production-runtime.yml` gira anche senza dipendenze.

### Aggiunto

- Drawer di navigazione per schermi sotto i 768 px.

### Migliorato

- Caricamento dei font senza bloccare il render della pagina.

### Documentazione

- README pubblico con modalità roguelike, requisiti, comandi e struttura; cronologia spostata in `docs/HISTORY.md`.
- Convenzione di branch, commit e versioni in `AGENTS.md`, con la skill `.agents/skills/git-workflow`.
