"""
Étapes du parcours (D-037).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:34
@ Description: Table sans aucun lien vers les cahiers
"""
import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    """Crée la table du parcours."""
    op.create_table(
        "parcours",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("appareil", sa.String, nullable=False),
        sa.Column("etape", sa.String, nullable=False),
        sa.Column("resultat", sa.String, nullable=False),
        sa.Column("minute", sa.Integer, nullable=False),
        sa.Column("duree_ms", sa.Integer),
    )
    op.create_index("ix_parcours_appareil", "parcours", ["appareil"])
    op.create_index("ix_parcours_minute", "parcours", ["minute"])
