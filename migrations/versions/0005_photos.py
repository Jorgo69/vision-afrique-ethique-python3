"""
Photos déjà reçues, et texte lu (F-01).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:52
@ Description: Empreintes seulement, jamais les photos
"""
import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade() -> None:
    """Ajoute le texte lu aux pages, et la table des photos reçues."""
    op.add_column("pages", sa.Column("lu", sa.Text))
    op.create_table(
        "photos",
        sa.Column("cahier_id", sa.String, sa.ForeignKey("cahiers.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("empreinte", sa.String, primary_key=True),
        sa.Column("page_id", sa.String, sa.ForeignKey("pages.id", ondelete="CASCADE"), nullable=False),
    )
    op.create_index("ix_photos_page_id", "photos", ["page_id"])
