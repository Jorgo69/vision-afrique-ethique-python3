"""
Retrouver un cahier par son code de secours.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 11:04
@ Description: Index sur l'empreinte du code
"""
from alembic import op

revision = "0006"
down_revision = "0005"


def upgrade() -> None:
    """Évite de parcourir tous les cahiers."""
    op.create_index("ix_acces_secours", "acces", ["secours"])
