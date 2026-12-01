"""carte sponsor iniziali dell'evento senza punti sponsor

Revision ID: f3b7d9e5a2c1
Revises: d4f7a2c9e1b3
Create Date: 2026-12-02 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "f3b7d9e5a2c1"
down_revision = "d4f7a2c9e1b3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Distingue le carte del tasto S da quelle iniziali dell'evento."""
    op.add_column(
        "card_gift",
        sa.Column("counts_points", sa.Boolean(), nullable=False, server_default=sa.text("1")),
    )


def downgrade() -> None:
    """Rimuove la distinzione: resta il comportamento del solo tasto S."""
    op.drop_column("card_gift", "counts_points")
