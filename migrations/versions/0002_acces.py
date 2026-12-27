"""
Clés d'accès, codes de secours et réponses déjà données (F-07).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:19
@ Description: Tout part avec le cahier quand il est supprimé
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    """Crée les tables d'accès et d'idempotence."""
    op.create_table(
        "acces",
        sa.Column("cahier_id", sa.String, sa.ForeignKey("cahiers.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("cle", sa.String, nullable=False),
        sa.Column("secours", sa.String, nullable=False),
    )
    op.create_table(
        "reponses",
        sa.Column("cahier_id", sa.String, sa.ForeignKey("cahiers.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("cle", sa.String, primary_key=True),
        sa.Column("demande", sa.String, nullable=False),
        sa.Column("statut", sa.Integer, nullable=False),
        sa.Column("corps", sa.Text, nullable=False),
        sa.Column("cree_le", sa.Integer, nullable=False),
    )
    op.create_index("ix_reponses_cree_le", "reponses", ["cree_le"])
