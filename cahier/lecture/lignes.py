"""
Remet les morceaux de texte d'une photo en lignes de cahier.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:52
@ Description: Position de chaque morceau, puis de haut en bas et de gauche à droite
"""
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Morceau:
    """Morceau de texte lu, avec sa position en pixels : gauche, milieu vertical et hauteur."""

    texte: str
    gauche: float
    milieu: float
    hauteur: float


def assembler(mots: Iterable[Morceau]) -> str:
    """
    Remet les morceaux en lignes, de haut en bas puis de gauche à droite.

    @param mots - morceaux dans un ordre quelconque
    @returns le texte, une ligne par ligne du cahier
    """
    lignes: list[list[Morceau]] = []
    for mot in sorted(mots, key=lambda m: m.milieu):
        # Comparer au dernier mot placé suit une ligne qui penche peu à peu
        if lignes and mot.milieu - lignes[-1][-1].milieu < mot.hauteur / 2:
            lignes[-1].append(mot)
        else:
            lignes.append([mot])
    return "\n".join(" ".join(m.texte for m in sorted(ligne, key=lambda m: m.gauche)) for ligne in lignes)
