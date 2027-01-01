"""
Refuse les photos dont l'empreinte serait trompeuse ou inutilisable.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 08:58
@ Description: Visage unique, assez grand, assez net. Limites mesurées sur LFW (D-047)

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 21:08
"""
from collections.abc import Sequence

import cv2
import numpy as np
from cv2.typing import MatLike
from numpy.typing import NDArray

from core.errors import ErrorCode
from services.controle_image import ImageRefusee

# En pixels. En dessous, les refus à tort augmentent vite : 2 % à 40 pixels, 15 % à 18
LARGEUR_MIN = 40
# Ne refuse presque aucune photo nette, même éclairée de côté, et 98 % ou plus des flous forts (D-074)
NETTETE_MIN = 0.06
# Côté des zones mesurées, en pixels du visage redressé
ZONE = 16
# Taille maximale de la copie du portrait, par rapport au portrait. À confirmer sur de vraies pièces
COPIE_MAX = 0.7


def controler_visages(largeurs: Sequence[float]) -> None:
    """
    Exige un seul visage, assez grand.

    @param largeurs - largeur en pixels de chaque visage trouvé
    @throws ImageRefusee s'il n'y en a aucun, plusieurs, ou s'il est trop petit
    """
    if not largeurs:
        raise ImageRefusee(ErrorCode.NO_FACE_DETECTED)
    # Choisir un visage à la place de l'appelant pourrait enregistrer la mauvaise personne
    if len(largeurs) > 1:
        raise ImageRefusee(ErrorCode.MULTIPLE_FACES)
    if largeurs[0] < LARGEUR_MIN:
        raise ImageRefusee(ErrorCode.FACE_TOO_SMALL)


def portrait_principal(largeurs: Sequence[float]) -> int:
    """
    Choisit le portrait d'une pièce, qui en porte souvent une copie pâle plus petite.

    @param largeurs - largeur en pixels de chaque visage trouvé
    @returns le rang du plus grand visage
    @throws ImageRefusee s'il n'y en a aucun, s'il est trop petit, ou si un autre est presque aussi grand
    """
    if not largeurs:
        raise ImageRefusee(ErrorCode.NO_FACE_DETECTED)
    rang = max(range(len(largeurs)), key=largeurs.__getitem__)
    # Deux grands visages : deux pièces, ou une personne qui tient la sienne. Ne pas choisir
    if any(i != rang and largeur > COPIE_MAX * largeurs[rang] for i, largeur in enumerate(largeurs)):
        raise ImageRefusee(ErrorCode.MULTIPLE_FACES)
    controler_visages([largeurs[rang]])
    return rang


def nettete(visage: MatLike) -> float:
    """
    Mesure la finesse des détails, sans dépendre de la lumière.

    @param visage - visage redressé, 112 x 112
    @returns 0 pour une image unie, plus la valeur est haute plus l'image est nette
    """
    gris = cv2.cvtColor(visage, cv2.COLOR_BGR2GRAY).astype(np.float64)
    # Lisser un peu : sinon, dans une photo sombre et floue, l'arrondi des pixels et les blocs
    # du JPEG passeraient pour des détails
    details = _variances(cv2.Laplacian(cv2.GaussianBlur(gris, (0, 0), 1), -1))
    # Contraste du voisinage proche, et non de tout le visage : sinon une fenêtre sur le côté, qui laisse
    # la moitié du visage dans l'ombre, ferait passer une photo nette pour floue
    contraste = _variances(gris - cv2.GaussianBlur(gris, (0, 0), 4))
    # Zone du milieu : un bord de joue ou un bout de décor ne décide pas pour tout le visage.
    # Au moins 1 : une zone unie n'a pas de contraste à comparer
    return float(np.median(details / np.maximum(contraste, 1)))


def _variances(image: NDArray[np.float64]) -> NDArray[np.float64]:
    """@returns la variance de chaque zone du centre du visage"""
    # Centre seulement : les bords montrent le décor, et le noir ajouté en redressant
    centre = image[16:96, 16:96]
    nombre = len(centre) // ZONE
    variances: NDArray[np.float64] = centre.reshape(nombre, ZONE, nombre, ZONE).var(axis=(1, 3))
    return variances


def controler_nettete(visage: MatLike) -> None:
    """
    Refuse un visage flou : deux inconnus flous se ressemblent, et l'un passerait pour l'autre.

    @param visage - visage redressé
    @throws ImageRefusee s'il est trop flou
    """
    if nettete(visage) < NETTETE_MIN:
        raise ImageRefusee(ErrorCode.FACE_BLURRY)
