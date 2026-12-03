import { api } from '$lib/api';

// Pool di mappe, eventi o meteo di un campionato (solo admin).
export type BoardPoolKind = 'mappe' | 'eventi' | 'meteo';

export interface BoardPoolField {
	label: string;
	value: string;
}

export interface BoardPoolCard {
	id: number;
	nome: string;
	image: string;
	// Falso quando la carta è già uscita dalla pool del campionato.
	in_pool: boolean;
	// Vero quando la carta è in pool ma non può essere estratta.
	blocked: boolean;
	fields: BoardPoolField[];
}

export interface BoardPoolCardPatch {
	in_pool?: boolean;
	blocked?: boolean;
}

export interface BoardPool {
	kind: BoardPoolKind;
	cards: BoardPoolCard[];
	// Modalità monouso del meteo: le carte estratte escono dalla pool.
	single_use: boolean;
}

// Il percorso del JSON è relativo a backend/media, servito da /media.
export function boardPoolImageUrl(image: string): string {
	return `/media/${image.replace(/\\/g, '/')}`;
}

// Errori: ApiError se non sei admin (403) o il campionato non esiste (404).
export function fetchBoardPool(championshipId: number, kind: BoardPoolKind): Promise<BoardPool> {
	return api<BoardPool>(`/championships/${championshipId}/board-pools/${kind}`);
}

// Espelle/reinserisce una carta oppure la blocca/sblocca (solo admin).
export function updateBoardPoolCard(
	championshipId: number,
	kind: BoardPoolKind,
	cardId: number,
	patch: BoardPoolCardPatch
): Promise<BoardPoolCard> {
	return api<BoardPoolCard>(
		`/championships/${championshipId}/board-pools/${kind}/cards/${cardId}`,
		{ method: 'PATCH', body: patch }
	);
}

// Attiva o disattiva il monouso del meteo (solo admin), con conferma lato UI.
export function updateMeteoSingleUse(championshipId: number, enabled: boolean): Promise<BoardPool> {
	return api<BoardPool>(`/championships/${championshipId}/board-pools/meteo/single-use`, {
		method: 'PUT',
		body: { enabled }
	});
}
