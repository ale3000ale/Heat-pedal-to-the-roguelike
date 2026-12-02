"""Carte sponsor iniziali dell'evento, distribuite al termine del draft.

L'evento estratto può indicare quante carte sponsor spettano a ogni pilota
presente. Le carte escono dalla pool sponsor del campionato ed entrano
nell'inventario sponsor del pilota. Non valgono punti sponsor: per questo le
righe ``CardGift`` create qui hanno ``counts_points`` a False.
"""
import random
from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.db.models.card_gift import CardGift
from app.db.models.championship import Championship
from app.db.models.deck import Deck
from app.db.models.pilot import Pilot
from app.db.models.race import Race
from app.services.cards.cards import CardEntry, card_key, dump_cards, parse_cards
from app.services.cards.gift_events import record_gift_action
from app.services.championship.race_setup import event_sponsor_cards
from app.services.shop.shop_draw import PackSoldOutError, draw_cards


class EventSponsorCardsError(ValueError):
    """L'evento richiede carte sponsor che la pool non può fornire."""


def _with_copies(inventory: Sequence[CardEntry], cards: Sequence[CardEntry]) -> list[CardEntry]:
    """Aggiunge le copie estratte all'inventario, sommando per nome."""
    by_key = {card_key(card.name): card.model_copy() for card in inventory}
    for card in cards:
        key = card_key(card.name)
        for _ in range(card.copies):
            found = by_key.get(key)
            by_key[key] = CardEntry(name=card.name, path=card.path, copies=1) if found is None else (
                found.model_copy(update={"copies": found.copies + 1})
            )
    return list(by_key.values())


def deal_event_sponsor_cards(
    db: Session,
    race: Race,
    pilot_ids: Sequence[int],
    *,
    rng: random.Random | None = None,
) -> dict[int, int]:
    """Distribuisce le carte sponsor dell'evento ai piloti presenti.

    Parametri: sessione sotto il lock del chiamante, gara appena creata, piloti
    presenti e generatore opzionale per i test. Ritorna le copie date a ogni
    pilota. Le carte sono estratte a caso senza rimpiazzo dalla pool sponsor.
    Nessun punto sponsor: le righe ``CardGift`` non contano nei suggerimenti.
    Errori: ``EventSponsorCardsError`` se la pool manca o non basta; tutte le
    scritture restano nella transazione del chiamante.
    """
    championship = db.get(Championship, race.championship_id)
    if championship is None:
        raise EventSponsorCardsError("Campionato non disponibile")
    count = event_sponsor_cards(championship.next_event_path)
    present = list(dict.fromkeys(pilot_ids))
    if count < 1 or not present:
        return {}
    pool_id = championship.sponsor_pool_deck_id
    pool_deck = db.get(Deck, pool_id) if pool_id is not None else None
    if pool_deck is None:
        raise EventSponsorCardsError(
            "Pool sponsor non disponibile: impossibile distribuire le carte dell'evento"
        )
    pool = parse_cards(pool_deck.cards)
    generator = rng or random.SystemRandom()
    dealt: dict[int, int] = {}
    for pilot_id in present:
        pilot = db.get(Pilot, pilot_id)
        if pilot is None or pilot.deleted_at is not None:
            raise EventSponsorCardsError("Pilota presente non disponibile")
        try:
            drawn, pool = draw_cards(pool, count, False, None, generator)
        except PackSoldOutError as exc:
            raise EventSponsorCardsError(
                f"Pool sponsor insufficiente: servono {count} carte per ogni pilota presente"
            ) from exc
        inventory_deck = db.get(Deck, pilot.sponsor_inventory_deck_id)
        if inventory_deck is None:
            raise EventSponsorCardsError("Inventario sponsor del pilota non disponibile")
        inventory_deck.cards = dump_cards(_with_copies(parse_cards(inventory_deck.cards), drawn))
        gifts = [
            CardGift(
                race_id=race.id,
                pilot_id=pilot.id,
                card_name=card.name,
                card_path=card.path,
                counts_points=False,
            )
            for card in drawn
            for _ in range(card.copies)
        ]
        db.add_all(gifts)
        db.flush()
        for gift in gifts:
            record_gift_action(db, race, pilot, gift, "card.gifted")
        dealt[pilot.id] = count
    pool_deck.cards = dump_cards(pool)
    return dealt
