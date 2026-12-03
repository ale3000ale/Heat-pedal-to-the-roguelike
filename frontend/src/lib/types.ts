// Ruoli previsti dal backend: l'admin gestisce tutto, il giudice chiude le gare,
// il player gestisce i propri piloti.
export type Role = 'admin' | 'judge' | 'player';

// Utente come lo restituisce il backend (mai la password).
export interface User {
	id: number;
	username: string;
	role: Role;
}

// Team dell'utente.
export interface Team {
	id: number;
	name: string;
}

// Riferimento a un campionato (id e nome).
export interface ChampionshipRef {
	id: number;
	name: string;
}

// Pilota come appare nell'elenco (senza i mazzi), con il campionato attivo se iscritto.
export interface Pilot {
	id: number;
	name: string;
	team_id: number | null;
	gold: number;
	sponsor: number;
	point: number;
	championship?: ChampionshipRef | null;
}

// Una riga di mazzo: una carta con il numero di copie possedute.
export interface CardEntry {
	name: string;
	path: string;
	copies: number;
}

// Pilota con i suoi mazzi (dettaglio) e il campionato attivo, se iscritto.
// L'inventario sponsor è in sola lettura: le carte sponsor non vanno nel mazzo da gioco.
// deck_locked è vero finché una gara del suo campionato non ha la revisione confermata:
// in quel periodo il mazzo non si può modificare.
export interface PilotDetail extends Pilot {
	inventory: CardEntry[];
	sponsor_inventory: CardEntry[];
	game_deck: CardEntry[];
	championship: ChampionshipRef | null;
	deck_locked?: boolean;
}

// Campionato come appare nell'elenco.
export interface Championship {
	id: number;
	name: string;
	date: string;
	is_closed: boolean;
	pilots_count: number;
}

// Pilota iscritto a un campionato, visibile a tutti.
export interface Entrant {
	id: number;
	name: string;
	team_id: number | null;
	point: number;
}

// Campionato con i piloti iscritti.
export interface ChampionshipDetail extends Championship {
	pilots: Entrant[];
	// Percorsi relativi a media delle carte estratte per la prossima gara.
	next_map_path: string | null;
	next_event_path: string | null;
	next_meteo_path: string | null;
	// Conteggi derivati da maps.json per la mappa estratta.
	next_map_stress: number | null;
	next_map_heat: number | null;
	next_map_curve: number | null;
	next_map_caselle: number | null;
	next_map_laps: number | null;
	// Carta meteo estratta: nome, modificatori e carte Heat spostate.
	next_meteo_name: string | null;
	next_meteo_heat: number | null;
	next_meteo_stress: number | null;
	next_meteo_heat_deck: number;
	next_meteo_heat_trash: number;
	// Effetto dell'evento estratto, decodificato in italiano dal backend.
	next_event_effect: string | null;
	next_event_labels: string[];
	next_event_sponsor_points: number;
	next_event_position_limit: number;
	next_event_position_points: number;
}

// Tipo di una pool di carte: modifiche o sponsor.
export type PoolKind = 'modifiche' | 'sponsor';

// Pool come appare nell'elenco: carte diverse e somma delle copie.
export interface Pool {
	id: number;
	name: string;
	kind: PoolKind;
	cards_count: number;
	copies_count: number;
}

// Pool con l'elenco delle sue carte.
export interface PoolDetail extends Pool {
	cards: CardEntry[];
}

// Esito della ricarica di una pool di base: carte aggiunte, rimosse (file sparito),
// già presenti e avvisi.
export interface ReloadResult {
	added: string[];
	removed: string[];
	already_present: number;
	warnings: string[];
}
