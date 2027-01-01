"""
Rend un verdict simple à partir des contrôles (T-17).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 16:11
@ Description: En cas de doute, un humain décide
"""
import datetime as dt
from dataclasses import dataclass
from enum import StrEnum

from identite.mrz import Piece


class Verdict(StrEnum):
    """Réponse donnée à l'application."""

    CORRESPOND = "correspond"
    NE_CORRESPOND_PAS = "ne_correspond_pas"
    A_VERIFIER = "a_verifier"


class Visage(StrEnum):
    """Comparaison du portrait avec les photos de la personne présente."""

    IDENTIQUE = "identique"
    DIFFERENT = "different"
    # De face oui, mais pas sur une photo tournée : portrait ancien, ou visage mélangé à un autre
    INCERTAIN = "incertain"
    ILLISIBLE = "illisible"


class Raison(StrEnum):
    """Ce qui empêche de répondre « correspond »."""

    VISAGE_DIFFERENT = "visage_different"
    VISAGE_INCERTAIN = "visage_incertain"
    PORTRAIT_ILLISIBLE = "portrait_illisible"
    LIGNES_CODEES_ILLISIBLES = "lignes_codees_illisibles"
    PIECE_EXPIREE = "piece_expiree"


@dataclass(frozen=True, slots=True)
class Decision:
    """Verdict et ses raisons."""

    verdict: Verdict
    raisons: tuple[Raison, ...]


_RAISONS = {
    Visage.DIFFERENT: Raison.VISAGE_DIFFERENT,
    Visage.INCERTAIN: Raison.VISAGE_INCERTAIN,
    Visage.ILLISIBLE: Raison.PORTRAIT_ILLISIBLE,
}


def decider(piece: Piece | None, visage: Visage, jour: dt.date) -> Decision:
    """
    @param piece - lignes codées, None si elles n'ont pas pu être lues
    @param visage - comparaison du portrait avec la personne
    @param jour - date du jour
    @returns « correspond » seulement si tout est lu, juste et valable
    """
    raisons = [_RAISONS[visage]] if visage in _RAISONS else []
    if piece is None:
        raisons.append(Raison.LIGNES_CODEES_ILLISIBLES)
    elif piece.expiree(jour):
        raisons.append(Raison.PIECE_EXPIREE)
    # Seul un visage différent est un refus net. Le reste peut venir d'une mauvaise photo
    verdict = Verdict.NE_CORRESPOND_PAS if visage is Visage.DIFFERENT else Verdict.A_VERIFIER if raisons else Verdict.CORRESPOND
    return Decision(verdict, tuple(raisons))
