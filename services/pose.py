"""
Lit le sens de la tête : de face, à gauche ou à droite.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 09:53
@ Description: Décalage du nez par rapport à l'axe yeux-bouche. Limites mesurées sur LFW (D-052)
"""
import math
from enum import Enum

import numpy as np
from numpy.typing import NDArray

# Au plus, pour être de face
FACE_MAX = 0.13
# Au moins, pour être tourné. Entre les deux : refusé, mieux vaut redemander que deviner
TOURNE_MIN = 0.30


class Sens(Enum):
    """Sens demandé. Gauche et droite sont celles de la personne, pas celles de l'image."""

    FACE = "face"
    GAUCHE = "gauche"
    DROITE = "droite"


def rotation(position: NDArray[np.float32]) -> float | None:
    """
    Mesure de combien le nez s'écarte de l'axe qui va du milieu des yeux au milieu de la bouche.

    Le nez dépasse du visage : il s'écarte quand une tête tourne, presque pas quand on incline
    une photo. La mesure ne dépend ni de la taille du visage ni de la tête penchée sur l'épaule.

    @param position - les 15 valeurs de YuNet, sur une photo non inversée
    @returns l'écart en largeurs d'yeux, positif vers la gauche de la personne, ou None si illisible
    """
    oeil_d, oeil_g, nez, bouche_d, bouche_g = position[4:14].reshape(5, 2).astype(np.float64)
    yeux, bouche = (oeil_d + oeil_g) / 2, (bouche_d + bouche_g) / 2
    # Moyenne des deux largeurs : plus stable que les yeux seuls
    travers = ((oeil_g - oeil_d) + (bouche_g - bouche_d)) / 2
    largeur = float(np.linalg.norm(travers))
    # « not > » plutôt que « <= » : écarte aussi les valeurs illisibles
    if not largeur > 0:
        return None
    u = travers / largeur
    axe, vers_nez = bouche - yeux, nez - yeux
    hauteur = float(axe[1] * u[0] - axe[0] * u[1])
    # Yeux et bouche presque à la même hauteur : aucun axe à suivre
    if not abs(hauteur) > 0.1 * largeur:
        return None
    avancee = float(vers_nez[1] * u[0] - vers_nez[0] * u[1]) / hauteur
    ecart = float((vers_nez - avancee * axe) @ u) / largeur
    return ecart if math.isfinite(ecart) else None


def sens(position: NDArray[np.float32]) -> Sens | None:
    """@returns le sens de la tête, ou None s'il n'est pas assez net pour décider"""
    ecart = rotation(position)
    if ecart is None:
        return None
    if abs(ecart) <= FACE_MAX:
        return Sens.FACE
    if abs(ecart) < TOURNE_MIN:
        return None
    return Sens.GAUCHE if ecart > 0 else Sens.DROITE
