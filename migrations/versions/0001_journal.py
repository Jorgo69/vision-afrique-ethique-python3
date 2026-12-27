"""
Cahiers et écritures, avec les blocages de la base (M-06).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:12
@ Description: Aucune écriture ne peut être modifiée, retirée ou insérée ailleurs qu'à la fin
"""
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None

BLOCAGES = (
    # Modifier : jamais
    """
    CREATE TRIGGER ecritures_non_modifiables BEFORE UPDATE ON ecritures
    BEGIN SELECT RAISE(ABORT, 'une écriture ne se modifie pas'); END
    """,
    # Effacer : seulement avec le cahier entier. Il est alors déjà parti quand ses écritures le suivent
    """
    CREATE TRIGGER ecritures_non_effacables BEFORE DELETE ON ecritures
    WHEN EXISTS (SELECT 1 FROM cahiers WHERE id = OLD.cahier_id)
    BEGIN SELECT RAISE(ABORT, 'une écriture ne s''efface pas'); END
    """,
    # Ajouter : seulement à la suite. Sans ce contrôle, INSERT OR REPLACE remplacerait une écriture
    """
    CREATE TRIGGER ecritures_a_la_suite BEFORE INSERT ON ecritures
    WHEN NEW.numero <> (SELECT COALESCE(MAX(numero), 0) + 1 FROM ecritures WHERE cahier_id = NEW.cahier_id)
    BEGIN SELECT RAISE(ABORT, 'une écriture s''ajoute à la suite'); END
    """,
    # INSERT OR REPLACE sur un cahier effacerait toutes ses écritures sans passer par la suppression
    """
    CREATE TRIGGER cahiers_non_remplacables BEFORE INSERT ON cahiers
    WHEN EXISTS (SELECT 1 FROM cahiers WHERE id = NEW.id)
    BEGIN SELECT RAISE(ABORT, 'ce cahier existe déjà'); END
    """,
)


def upgrade() -> None:
    """Crée les deux tables et leurs blocages."""
    op.create_table(
        "cahiers",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("cree_le", sa.String, nullable=False),
        sa.Column("sceau", sa.String, nullable=False),
    )
    op.create_table(
        "ecritures",
        sa.Column("cahier_id", sa.String, sa.ForeignKey("cahiers.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("numero", sa.Integer, primary_key=True),
        sa.Column("contenu", sa.Text, nullable=False),
        sa.Column("empreinte", sa.String, nullable=False),
    )
    for blocage in BLOCAGES:
        op.execute(blocage)
