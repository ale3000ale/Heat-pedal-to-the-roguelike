"""Estrazione di mappa, evento e meteo per la prossima gara dalle pool del campionato."""
import json
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.config import MEDIA_DIR
from app.db.models.championship import Championship
from app.schemas.core.events import EventCreate
from app.services.championship.board_pools import (
    BoardPoolEmptyError,
    BoardPoolFilesError,
    draw_card,
)
from app.services.championship.championships import ChampionshipClosedError, get_championship
from app.services.championship.event_effects import EventEffects, parse_effect
from app.services.core.event_log import append_event
from app.services.core.sqlite_write_lock import SQLiteWriteLockError, acquire_sqlite_write_lock
from app.services.draft.draft_guards import require_no_draft
from app.services.race.races import RaceInProgressError, has_race_in_progress

MAPS_FILENAME = "maps.json"
EVENTS_FILENAME = "events.json"
METEO_FILENAME = "meteo.json"
JSON_DIR_NAMES = ("json", "JSON")


class RaceSetupFilesError(Exception):
    """Mappa o evento non disponibili."""


class RaceSetupAlreadyExistsError(Exception):
    """Il setup della prossima gara è già stato preparato."""


class RaceSetupNotReadyError(Exception):
    """Non c'è un setup da annullare."""


class RaceSetupConflictError(Exception):
    """Il lock non consente un setup coerente; nessun retry automatico."""


def _json_path(filename: str) -> Path:
    """Trova un JSON del catalogo accettando sia backend/json sia backend/JSON."""
    base = MEDIA_DIR.parent
    for name in JSON_DIR_NAMES:
        candidate = base / name / filename
        if candidate.is_file():
            return candidate
    return base / JSON_DIR_NAMES[0] / filename


def _maps_json_path() -> Path:
    return _json_path(MAPS_FILENAME)


def _catalog_item(filename: str, path: str | None) -> dict | None:
    """Restituisce la voce del catalogo il cui percorso immagine corrisponde."""
    target = _normalized_path(path)
    if not target:
        return None
    try:
        items = json.loads(_json_path(filename).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    if not isinstance(items, list):
        return None
    for item in items:
        if isinstance(item, dict) and _normalized_path(item.get("image")) == target:
            return item
    return None


def _normalized_path(value: object) -> str:
    return value.replace("\\", "/").strip().lower() if isinstance(value, str) else ""


def _non_negative_int(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _signed_int(value: object) -> int | None:
    """Intero con segno da un campo JSON; None se assente o non valido."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


@dataclass(frozen=True)
class MeteoStats:
    """Valori della carta meteo estratta, letti da meteo.json."""

    nome: str | None
    heat: int | None
    stress: int | None
    heat_deck: int
    heat_trash: int


@dataclass(frozen=True)
class RaceMapStats:
    """Valori della mappa già modificati dall'effetto dell'evento estratto."""

    stress: int | None
    heat: int | None
    curve: int | None
    caselle: int | None
    laps: int | None


def map_stats(
    map_path: str | None,
) -> tuple[int | None, int | None, int | None, int | None]:
    """Restituisce stress, heat, curve e caselle della mappa estratta da maps.json."""
    item = _catalog_item(MAPS_FILENAME, map_path)
    if item is None:
        return None, None, None, None
    return (
        _non_negative_int(item.get("stress")),
        _non_negative_int(item.get("heat")),
        _non_negative_int(item.get("curve")),
        _non_negative_int(item.get("caselle")),
    )


def map_laps(map_path: str | None) -> int | None:
    """Giri della mappa estratta, letti da maps.json."""
    item = _catalog_item(MAPS_FILENAME, map_path)
    return _non_negative_int(item.get("giri")) if item is not None else None


def _adjusted(value: int | None, delta: int) -> int | None:
    """Applica un modificatore senza scendere sotto zero; None resta None."""
    return None if value is None else max(0, value + delta)


def meteo_stats(meteo_path: str | None) -> MeteoStats:
    """Carta meteo estratta: nome, modificatori e carte Heat spostate."""
    item = _catalog_item(METEO_FILENAME, meteo_path)
    if item is None:
        return MeteoStats(nome=None, heat=None, stress=None, heat_deck=0, heat_trash=0)
    nome = item.get("nome")
    return MeteoStats(
        nome=nome if isinstance(nome, str) and nome.strip() else None,
        heat=_signed_int(item.get("heat")),
        stress=_signed_int(item.get("stress")),
        heat_deck=_non_negative_int(item.get("heatDeck")) or 0,
        heat_trash=_non_negative_int(item.get("heatTrash")) or 0,
    )


def race_map_stats(
    map_path: str | None, event_path: str | None, meteo_path: str | None = None
) -> RaceMapStats:
    """Valori di mappa, evento e meteo combinati per la scheda della prossima gara."""
    stress, heat, curve, caselle = map_stats(map_path)
    effect = event_effects(event_path)
    meteo = meteo_stats(meteo_path)
    # Il meteo modifica Heat e Stress; le carte Heat spostate nel mazzo o nel
    # cestino escono dal totale mostrato accanto alla mappa.
    heat = _adjusted(heat, (effect.heat or 0) + (meteo.heat or 0))
    heat = _adjusted(heat, -(meteo.heat_deck + meteo.heat_trash))
    return RaceMapStats(
        stress=_adjusted(stress, (effect.stress or 0) + (meteo.stress or 0)),
        heat=heat,
        curve=curve,
        caselle=caselle,
        laps=_adjusted(map_laps(map_path), effect.laps or 0),
    )


def event_effects(event_path: str | None) -> EventEffects:
    """Effetto strutturato dell'evento estratto, letto da events.json."""
    item = _catalog_item(EVENTS_FILENAME, event_path)
    return parse_effect(item.get("effetto")) if item is not None else EventEffects()


def event_sponsor_cards(event_path: str | None) -> int:
    """Carte sponsor che l'evento assegna a ogni pilota presente, da events.json."""
    item = _catalog_item(EVENTS_FILENAME, event_path)
    return (_non_negative_int(item.get("sponsor")) or 0) if item is not None else 0


def map_card_counts(map_path: str | None) -> tuple[int | None, int | None]:
    """Restituisce stress e heat della mappa estratta, letti da maps.json."""
    stress, heat, _, _ = map_stats(map_path)
    return stress, heat


def _draw(championship: Championship, kind: str) -> str:
    """Percorso relativo a media della carta estratta dalla pool del campionato."""
    try:
        return draw_card(championship, kind)["image"]
    except (BoardPoolEmptyError, BoardPoolFilesError) as exc:
        raise RaceSetupFilesError(str(exc)) from exc


def _draw_meteo(championship: Championship) -> str | None:
    """Carta meteo della prossima gara; None se non ce ne sono disponibili.

    Il meteo non è obbligatorio: con la pool esaurita il setup resta valido e
    l'interfaccia mostra un segnaposto al posto della carta.
    """
    try:
        return draw_card(championship, "meteo")["image"]
    except (BoardPoolEmptyError, BoardPoolFilesError):
        return None


def prepare_next_race(db: Session, championship_id: int) -> Championship:
    """Prepara mappa, evento e meteo della prossima gara in una transazione protetta.

    Parametri: sessione e campionato. Ritorna il campionato aggiornato. Rifiuta
    campionato chiuso, gara non conclusa, draft attiva o setup già presente.
    L'estrazione non consuma le pool: il consumo avviene alla prima registrazione
    dei risultati. Il meteo è facoltativo: se la pool è esaurita il setup riesce
    comunque. Il segnale SSE, i percorsi e il commit condividono la stessa
    transazione; errori di dominio, lock o SQL causano rollback senza retry.
    """
    try:
        acquire_sqlite_write_lock(db)
        championship = get_championship(db, championship_id)
        if championship.is_closed:
            raise ChampionshipClosedError
        if has_race_in_progress(db, championship_id):
            raise RaceInProgressError
        require_no_draft(db, championship_id)
        if championship.next_map_path or championship.next_event_path:
            raise RaceSetupAlreadyExistsError("Il setup della prossima gara è già pronto")
        # Lettura di catalogo e immagini dentro il lock, prima di qualunque scrittura.
        map_path = _draw(championship, "mappe")
        event_path = _draw(championship, "eventi")
        meteo_path = _draw_meteo(championship)
        championship.next_map_path = map_path
        championship.next_event_path = event_path
        championship.next_meteo_path = meteo_path
        append_event(db, EventCreate(
            type="championship.setup_changed", championship_id=championship_id
        ))
        db.commit()
        db.refresh(championship)
        return championship
    except SQLiteWriteLockError as exc:
        db.rollback()
        raise RaceSetupConflictError from exc
    except OperationalError as exc:
        db.rollback()
        code = getattr(exc.orig, "sqlite_errorcode", 0) or 0
        if (code & 255) in (5, 6):
            raise RaceSetupConflictError from exc
        raise
    except Exception:
        db.rollback()
        raise


def cancel_next_race(db: Session, championship_id: int) -> Championship:
    """Svuota mappa, evento e meteo della prossima gara senza restituirli alla pool.

    Il consumo della pool avviene solo alla prima registrazione dei risultati,
    quindi annullare il setup non riporta indietro nulla. Rifiuta campionato
    chiuso, gara in corso e assenza di setup; commit ed evento sono atomici.
    """
    try:
        acquire_sqlite_write_lock(db)
        championship = get_championship(db, championship_id)
        if championship.is_closed:
            raise ChampionshipClosedError
        if has_race_in_progress(db, championship_id):
            raise RaceInProgressError
        if not (
            championship.next_map_path
            or championship.next_event_path
            or championship.next_meteo_path
        ):
            raise RaceSetupNotReadyError("Nessun setup da annullare")
        championship.next_map_path = None
        championship.next_event_path = None
        championship.next_meteo_path = None
        append_event(db, EventCreate(
            type="championship.setup_changed", championship_id=championship_id
        ))
        db.commit()
        db.refresh(championship)
        return championship
    except SQLiteWriteLockError as exc:
        db.rollback()
        raise RaceSetupConflictError from exc
    except OperationalError as exc:
        db.rollback()
        code = getattr(exc.orig, "sqlite_errorcode", 0) or 0
        if (code & 255) in (5, 6):
            raise RaceSetupConflictError from exc
        raise
    except Exception:
        db.rollback()
        raise
