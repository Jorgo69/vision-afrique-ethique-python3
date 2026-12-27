"""
Pages saisies, en attente de validation (M-08).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:22
@ Description: Brouillons, modifiables et effaçables
"""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    """Crée la table des pages."""
    op.create_table(
        "pages",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("cahier_id", sa.String, sa.ForeignKey("cahiers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("date_envoi", sa.String, nullable=False),
        sa.Column("contenu", sa.Text),
    )
    op.create_index("ix_pages_cahier_id", "pages", ["cahier_id"])
