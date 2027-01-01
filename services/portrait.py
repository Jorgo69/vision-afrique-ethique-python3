"""
Trouve le portrait d'une pièce d'identité, même petit, même couché sur une feuille scannée.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 17:51
@ Description: Quatre sens essayés, puis un second regard de près (D-068)
"""
from collections.abc import Callable, Sequence
from typing import Protocol

import cv2
import numpy as np
from cv2.typing import MatLike
from numpy.typing import NDArray

_SENS = (None, cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_90_COUNTERCLOCKWISE, cv2.ROTATE_180)
# Cadre du second regard, en largeurs de visage : assez large pour la tête entière
_CADRE = 2.5


class Trouve(Protocol):
    """Visage trouvé : sa largeur, et sa position dont la dernière valeur est la certitude."""

    @property
    def largeur(self) -> float:
        """@returns la largeur en pixels"""
        ...

    @property
    def position(self) -> NDArray[np.float32]:
        """@returns cadre, points du visage, certitude"""
        ...


def trouver_portrait[V: Trouve](
    image: MatLike, detecter: Callable[[MatLike], list[V]], choisir: Callable[[Sequence[float]], int]
) -> tuple[MatLike, V]:
    """
    @param image - photo ou scan de la pièce
    @param detecter - trouve les visages droits d'une image
    @param choisir - rang du portrait parmi les largeurs trouvées, ou refus
    @returns l'image cadrée et tournée, et le portrait dans cette image
    @throws ImageRefusee si `choisir` refuse
    """
    # Essayer tous les sens : un visage couché est parfois trouvé quand même, mais avec les yeux mal placés
    essais = [image if sens is None else cv2.rotate(image, sens) for sens in _SENS]
    trouves = [(essai, detecter(essai)) for essai in essais]
    droite, visages = max(trouves, key=lambda t: max((float(v.position[-1]) for v in t[1]), default=-1.0))
    # Sans visage, choisir refuse
    portrait = visages[choisir([v.largeur for v in visages])]

    # Sur une feuille A4, le visage n'occupe que quelques pixels de la copie réduite : ses points sont imprécis
    gauche, haut, largeur, hauteur = (float(v) for v in portrait.position[:4])
    marge = _CADRE * max(largeur, hauteur) / 2
    x, y = gauche + largeur / 2, haut + hauteur / 2
    cadre = droite[max(0, int(y - marge)) : int(y + marge), max(0, int(x - marge)) : int(x + marge)]
    if not cadre.size:
        return droite, portrait
    # Le même visage seulement : jamais la petite copie pâle voisine
    proches = [v for v in detecter(cadre) if 0.7 < v.largeur / largeur < 1.4]
    return (cadre, max(proches, key=lambda v: float(v.position[-1]))) if proches else (droite, portrait)
