"""
Tables du cahier. Les règles que la base impose elle-même sont dans migrations/.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:12
@ Description: Cahiers et écritures
"""
from sqlalchemy import Column, ForeignKey, Integer, MetaData, String, Table, Text

metadonnees = MetaData()

cahiers = Table(
    "cahiers",
    metadonnees,
    Column("id", String, primary_key=True),
    Column("cree_le", String, nullable=False),
    # Nombre d'écritures et empreinte de la dernière, signés : révèle une fin de journal supprimée
    Column("sceau", String, nullable=False),
)

ecritures = Table(
    "ecritures",
    metadonnees,
    Column("cahier_id", String, ForeignKey("cahiers.id", ondelete="CASCADE"), primary_key=True),
    Column("numero", Integer, primary_key=True),
    Column("contenu", Text, nullable=False),
    # Condensat de cette écriture et de la précédente : en changer une se voit sur toutes les suivantes
    Column("empreinte", String, nullable=False),
)
