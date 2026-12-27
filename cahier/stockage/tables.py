"""
Tables du cahier. Les règles que la base impose elle-même sont dans migrations/.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:12
@ Description: Cahiers et écritures

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 11:04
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

# À part des cahiers : aucune clé en clair, seulement de quoi vérifier celle qu'on reçoit
acces = Table(
    "acces",
    metadonnees,
    Column("cahier_id", String, ForeignKey("cahiers.id", ondelete="CASCADE"), primary_key=True),
    Column("cle", String, nullable=False),
    Column("secours", String, nullable=False, index=True),
)

# Réponses déjà données, pour répondre pareil à une demande renvoyée après une coupure
reponses = Table(
    "reponses",
    metadonnees,
    Column("cahier_id", String, ForeignKey("cahiers.id", ondelete="CASCADE"), primary_key=True),
    Column("cle", String, primary_key=True),
    Column("demande", String, nullable=False),
    Column("statut", Integer, nullable=False),
    Column("corps", Text, nullable=False),
    # En secondes depuis 1970
    Column("cree_le", Integer, nullable=False, index=True),
)

# Pages saisies, pas encore dans les comptes. Une page validée perd son contenu : il est dans les écritures
pages = Table(
    "pages",
    metadonnees,
    Column("id", String, primary_key=True),
    Column("cahier_id", String, ForeignKey("cahiers.id", ondelete="CASCADE"), nullable=False, index=True),
    # Augmente à chaque changement : on ne valide jamais autre chose que ce qui a été vu
    Column("version", Integer, nullable=False),
    Column("date_envoi", String, nullable=False),
    # NULL une fois la page validée
    Column("contenu", Text),
    # Texte lu sur la photo, une ligne de JSON. NULL pour une page saisie à la main, ou validée
    Column("lu", Text),
)

# Photos déjà reçues (F-01). Seulement l'empreinte : la photo elle-même n'est pas gardée
photos = Table(
    "photos",
    metadonnees,
    Column("cahier_id", String, ForeignKey("cahiers.id", ondelete="CASCADE"), primary_key=True),
    Column("empreinte", String, primary_key=True),
    # Jeter la page permet de renvoyer sa photo
    Column("page_id", String, ForeignKey("pages.id", ondelete="CASCADE"), nullable=False, index=True),
)
