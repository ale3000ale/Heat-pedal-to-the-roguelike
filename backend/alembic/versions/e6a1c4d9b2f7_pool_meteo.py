"""pool meteo e monouso per campionato

Revision ID: e6a1c4d9b2f7
Revises: f3b7d9e5a2c1
Create Date: 2026-12-02 20:45:00.000000

"""
import json
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = "e6a1c4d9b2f7"
down_revision = "f3b7d9e5a2c1"
branch_labels = None
depends_on = None

BACKEND_DIR = Path(__file__).resolve().parents[2]
JSON_DIR_NAMES = ("JSON", "json")


def _catalog_ids(filename: str) -> list[int]:
    """ID del catalogo letto dai JSON; lista vuota se il file non è disponibile."""
    for name in JSON_DIR_NAMES:
        path = BACKEND_DIR / name / filename
        if not path.is_file():
            continue
        try:
            items = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            return []
        if not isinstance(items, list):
            return []
        ids: list[int] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            value = item.get("id")
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                continue
            if value not in ids:
                ids.append(value)
        return ids
    return []


def upgrade() -> None:
    """Aggiunge la pool meteo, il monouso e cancella i setup già preparati."""
    op.add_column("championship", sa.Column("meteo_pool_ids", sa.Text(), nullable=True))
    op.add_column(
        "championship",
        sa.Column("meteo_single_use", sa.Boolean(), nullable=False, server_default=sa.text("0")),
    )
    op.add_column("championship", sa.Column("next_meteo_path", sa.String(), nullable=True))
    meteo_ids = _catalog_ids("meteo.json")
    # Con catalogo non disponibile la colonna resta NULL: la pool verrà inizializzata
    # alla prima operazione che ne ha bisogno.
    if meteo_ids:
        op.get_bind().execute(
            sa.text("UPDATE championship SET meteo_pool_ids = :ids"),
            {"ids": json.dumps(meteo_ids)},
        )
    # I setup preparati prima del meteo non hanno la carta: vanno annullati.
    op.get_bind().execute(
        sa.text("UPDATE championship SET next_map_path = NULL, next_event_path = NULL")
    )


def downgrade() -> None:
    """Rimuove monouso, percorso e pool del meteo."""
    op.drop_column("championship", "next_meteo_path")
    op.drop_column("championship", "meteo_single_use")
    op.drop_column("championship", "meteo_pool_ids")
