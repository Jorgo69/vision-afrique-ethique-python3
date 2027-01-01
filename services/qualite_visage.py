"""
Refuse les photos dont l'empreinte serait trompeuse ou inutilisable.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 08:58
@ Description: Visage unique, assez grand, assez net. Limites mesurées sur LFW (D-047)

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 16:13
"""
from collections.abc import Sequence

import cv2
import numpy as np
from cv2.typing import MatLike

from core.errors import ErrorCode
from services.controle_image import ImageRefusee

# En pixels. En dessous, les refus à tort augmentent vite : 2 % à 40 pixels, 15 % à 18
LARGEUR_MIN = 40
# Refuse 0,5 % des photos nettes, et 98 % ou plus des flous forts, même sombres
NETTETE_MIN = 0.005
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
    # Centre seulement : les bords montrent le décor, et le noir ajouté en redressant
    gris = cv2.cvtColor(visage, cv2.COLOR_BGR2GRAY)[16:96, 16:96].astype(np.float64)
    contraste = float(gris.var())
    if contraste == 0:
        return 0.0
    # Lisser un peu : sinon, dans une photo sombre et floue, l'arrondi des pixels et les blocs
    # du JPEG passeraient pour des détails
    details = float(cv2.Laplacian(cv2.GaussianBlur(gris, (0, 0), 1), -1).var())
    # Diviser par le contraste : sinon une photo sombre mais nette passerait pour floue
    return details / contraste


def controler_nettete(visage: MatLike) -> None:
    """
    Refuse un visage flou : deux inconnus flous se ressemblent, et l'un passerait pour l'autre.

    @param visage - visage redressé
    @throws ImageRefusee s'il est trop flou
    """
    if nettete(visage) < NETTETE_MIN:
        raise ImageRefusee(ErrorCode.FACE_BLURRY)
