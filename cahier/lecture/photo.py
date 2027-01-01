"""
De la photo à la page proposée. La photo n'est jamais gardée (D-059).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:52
@ Description: Copie propre, lecture, conseil si la photo est floue

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 16:56
"""
import datetime as dt
from dataclasses import dataclass
from enum import StrEnum

import cv2
import numpy as np
from cv2.typing import MatLike

from cahier.domaine.ligne import Manque
from cahier.lecture.analyse import Lecture, analyser
from cahier.lecture.lignes import assembler
from cahier.lecture.moteur import obtenir_moteur
from cahier.lecture.precise import lire_precisement
from core.errors import ErrorCode
from services.controle_image import ImageRefusee
from services.copie_propre import ouvrir_proprement

# Une page de cahier tient dans 2 000 pixels, et le moteur réduit de toute façon au-delà
COTE_MAX = 2_000
LIGNES_MAX = 100
# Une ligne sur trois au moins doit porter un nombre. Mesuré : 21 % au plus sur des pages d'école et de notes,
# 75 % au moins sur des pages de ventes, même mal lues (D-063)
PART_CHIFFREE = 3
# Entre un flou léger, lu sans faute sur les pages d'essai, et un flou qui fait perdre des sommes
NETTETE_MIN = 0.002


class Conseil(StrEnum):
    """Ce qui a pu gêner la lecture, à dire au commerçant."""

    PHOTO_FLOUE = "photo_floue"


@dataclass(frozen=True, slots=True)
class PhotoLue:
    """Page proposée, et ce qui a pu gêner."""

    lecture: Lecture
    conseils: tuple[Conseil, ...]


def lire_photo(contenu: bytes, date_envoi: dt.date, precise: bool = False) -> PhotoLue:
    """
    Lit une page de cahier. Plusieurs secondes de calcul : à lancer hors de la boucle.

    @param contenu - fichier reçu, quelconque
    @param date_envoi - jour du serveur
    @param precise - avec le modèle précis, en deux à trois minutes
    @returns la page proposée
    @throws ImageRefusee si la photo est piégée, sans texte, sans ventes, ou contient trop de lignes
    """
    propre = ouvrir_proprement(contenu)
    propre.thumbnail((COTE_MAX, COTE_MAX))
    # Pillow donne rouge, vert, bleu. OpenCV et le moteur attendent l'inverse
    image: MatLike = np.asarray(propre)[:, :, ::-1].copy()
    lignes = lire_precisement(propre) if precise else assembler(obtenir_moteur().lire(image)).split("\n")
    lecture = analyser(lignes, date_envoi)

    if not lecture.page.lignes and lecture.page.total is Manque.ABSENT:
        raise ImageRefusee(ErrorCode.NO_TEXT_FOUND)
    # Une page d'école donnerait des dizaines de ventes vides à jeter une par une
    if lecture.page.total is Manque.ABSENT and lecture.chiffrees * PART_CHIFFREE < len(lecture.page.lignes):
        raise ImageRefusee(ErrorCode.NOT_A_SALES_PAGE)
    # Couper en silence ferait disparaître des ventes
    if len(lecture.page.lignes) > LIGNES_MAX:
        raise ImageRefusee(ErrorCode.TOO_MANY_LINES)
    return PhotoLue(lecture, (Conseil.PHOTO_FLOUE,) if nettete(image) < NETTETE_MIN else ())


def nettete(image: MatLike) -> float:
    """
    Mesure la finesse des traits, sans dépendre de la lumière.

    @param image - photo de la page
    @returns 0 pour une image unie, plus la valeur est haute plus l'image est nette
    """
    gris = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float32)
    contraste = float(gris.var())
    if contraste == 0:
        return 0.0
    # Lisser un peu : sinon le grain d'une photo sombre passerait pour des détails
    details = float(cv2.Laplacian(cv2.GaussianBlur(gris, (0, 0), 1), -1).var())
    return details / contraste
