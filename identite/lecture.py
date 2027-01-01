"""
Trouve les lignes codées sur la photo d'une pièce.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 16:13
@ Description: Photo lue puis oubliée, comme celles des visages
"""
import datetime as dt

import cv2
import numpy as np
from cv2.typing import MatLike

from cahier.lecture.lignes import assembler
from cahier.lecture.moteur import obtenir_moteur
from identite.mrz import MrzRefusee, Piece, lire_mrz
from services.copie_propre import ouvrir_proprement

# Les lignes codées restent lisibles à cette taille, et la lecture prend deux à quatre secondes
COTE_MAX = 1_600
# La plus courte fait 30 signes, dont une partie des « < » peut manquer
LONGUEUR_MIN = 18
# Droite, puis à l'envers. Le moteur redresse lui-même un texte couché, mais dans un seul sens : ces deux essais suffisent
_ROTATIONS = (None, cv2.ROTATE_180)


def lire_piece(contenu: bytes, jour: dt.date) -> Piece | None:
    """
    Plusieurs secondes de calcul : à lancer hors de la boucle.

    @param contenu - fichier reçu, quelconque
    @param jour - date du jour
    @returns la pièce, ou None si ses lignes codées ne sont pas lues sans erreur
    @throws ImageRefusee si la photo est piégée ou illisible
    """
    propre = ouvrir_proprement(contenu)
    propre.thumbnail((COTE_MAX, COTE_MAX))
    # Pillow donne rouge, vert, bleu. OpenCV et le moteur attendent l'inverse
    image: MatLike = np.asarray(propre)[:, :, ::-1].copy()
    for rotation in _ROTATIONS:
        tournee = image if rotation is None else cv2.rotate(image, rotation)
        lignes = [x for x in assembler(obtenir_moteur().lire(tournee, sens=False)).split("\n") if _codee(x)]
        if piece := _chercher(lignes, jour):
            return piece
        # Des lignes codées vues mais fausses : tourner la photo n'y changera rien
        if len(lignes) > 1:
            return None
    return None


def _codee(ligne: str) -> bool:
    """@returns True si la ligne ressemble à une ligne codée"""
    return len(ligne.replace(" ", "")) >= LONGUEUR_MIN and ("<" in ligne or "«" in ligne)


def _chercher(lignes: list[str], jour: dt.date) -> Piece | None:
    """@returns la pièce écrite dans deux ou trois lignes qui se suivent"""
    for nombre in (3, 2):
        for debut in range(len(lignes) - nombre + 1):
            try:
                return lire_mrz(lignes[debut : debut + nombre], jour)
            except MrzRefusee:
                continue
    return None
