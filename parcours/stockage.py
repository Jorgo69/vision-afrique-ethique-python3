"""
Garde les étapes, puis les efface.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:34
@ Description: Table à part, sans aucun lien vers un cahier
"""
import time
from collections.abc import Sequence

from sqlalchemy import Column, Index, Integer, String, Table, delete, func, insert, select

from cahier.stockage.base import ecrire, lire
from cahier.stockage.tables import metadonnees
from core.config import settings
from parcours.evenements import Evenement, Resultat, etape_nommee

# Un usage normal en est loin. Au-delà, un appareil remplirait le disque
PAR_APPAREIL_MAX = 5_000

evenements = Table(
    "parcours",
    metadonnees,
    Column("id", Integer, primary_key=True),
    Column("appareil", String, nullable=False),
    Column("etape", String, nullable=False),
    Column("resultat", String, nullable=False),
    Column("minute", Integer, nullable=False, index=True),
    Column("duree_ms", Integer),
    Index("ix_parcours_appareil", "appareil"),
)


def minute_actuelle() -> int:
    """@returns les minutes écoulées depuis 1970"""
    return int(time.time() // 60)


def noter(nouveaux: Sequence[Evenement]) -> int:
    """
    Garde des étapes d'un même appareil.

    @param nouveaux - étapes, toutes du même appareil
    @returns combien sont gardées : moins que reçu si l'appareil atteint son plafond
    """
    if not nouveaux:
        return 0
    with ecrire() as connexion:
        deja = connexion.scalar(
            select(func.count()).select_from(evenements).where(evenements.c.appareil == nouveaux[0].appareil)
        )
        retenus = nouveaux[: max(0, PAR_APPAREIL_MAX - (deja or 0))]
        if retenus:
            connexion.execute(
                insert(evenements),
                [
                    {
                        "appareil": e.appareil,
                        "etape": e.etape.value,
                        "resultat": e.resultat.value,
                        "minute": e.minute,
                        "duree_ms": e.duree_ms,
                    }
                    for e in retenus
                ],
            )
    return len(retenus)


def _limite() -> int:
    """@returns la minute avant laquelle plus rien ne doit être gardé"""
    return minute_actuelle() - settings.PARCOURS_JOURS * 24 * 60


def effacer_anciens() -> int:
    """@returns combien d'étapes trop vieilles viennent d'être effacées"""
    with ecrire() as connexion:
        return connexion.execute(delete(evenements).where(evenements.c.minute < _limite())).rowcount


def oublier(appareil: str) -> int:
    """
    Efface tout le parcours d'un appareil.

    @param appareil - repère propre au suivi
    @returns combien d'étapes viennent d'être effacées
    """
    with ecrire() as connexion:
        return connexion.execute(delete(evenements).where(evenements.c.appareil == appareil)).rowcount


def relire() -> list[Evenement]:
    """@returns les étapes encore valables, par appareil et dans l'ordre"""
    colonnes = evenements.c
    with lire() as connexion:
        lignes = connexion.execute(
            select(colonnes.appareil, colonnes.etape, colonnes.resultat, colonnes.minute, colonnes.duree_ms)
            .where(colonnes.minute >= _limite())
            .order_by(colonnes.appareil, colonnes.minute, colonnes.id)
        ).all()
    return [
        Evenement(ligne.appareil, etape_nommee(ligne.etape), Resultat(ligne.resultat), ligne.minute, ligne.duree_ms)
        for ligne in lignes
    ]
