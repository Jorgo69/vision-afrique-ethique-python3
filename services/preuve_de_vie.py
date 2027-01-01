"""
Vérifie que les photos suivent le défi et montrent une seule et même personne.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 09:58
@ Description: Sens de la tête, même visage partout, comparaison au token (D-050)

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 20:50
"""
from collections.abc import Sequence
from itertools import combinations

import numpy as np
from numpy.typing import NDArray

from core.errors import ErrorCode
from core.logger import setup_logger
from security import meme_personne
from services.controle_image import ImageRefusee
from services.face_extractor import analyser_visage
from services.pose import Sens, sens

logger = setup_logger(__name__)


def verifier_photos(contenus: Sequence[bytes], ordres: Sequence[Sens]) -> list[NDArray[np.float32]]:
    """
    Contrôle les photos dans l'ordre, et s'arrête à la première mauvaise.

    @param contenus - fichiers déjà contrôlés, un par ordre
    @param ordres - sens demandés par le défi
    @returns l'empreinte de chaque photo. La première est toujours de face
    @throws ImageRefusee avec le numéro de la photo, ou DIFFERENT_PEOPLE sans numéro
    @throws RuntimeError, ValueError si l'analyse tombe en panne
    """
    empreintes = []
    for numero, (contenu, ordre) in enumerate(zip(contenus, ordres, strict=True), start=1):
        try:
            analyse = analyser_visage(contenu)
        except ImageRefusee as e:
            raise ImageRefusee(e.code, numero) from e
        if sens(analyse.position) is not ordre:
            raise ImageRefusee(ErrorCode.WRONG_HEAD_POSITION, numero)
        empreintes.append(analyse.empreinte)

    # Chaque photo tournée contre chaque photo de face : sinon quelqu'un ferait le mouvement à la place de la
    # personne. Gauche contre droite, non : ce sont deux côtés du visage, et la bonne personne était refusée (E-023)
    paires = [
        (une, autre)
        for (un_sens, une), (autre_sens, autre) in combinations(zip(ordres, empreintes, strict=True), 2)
        if {un_sens, autre_sens} != {Sens.GAUCHE, Sens.DROITE}
    ]
    # En développement seulement : la ressemblance exacte aiderait à imiter quelqu'un
    logger.debug("Photos comparées", extra={"champs": {"plus_faible": round(min(float(a @ b) for a, b in paires), 2)}})
    if not all(meme_personne(une, autre) for une, autre in paires):
        raise ImageRefusee(ErrorCode.DIFFERENT_PEOPLE)
    return empreintes


def correspond(empreintes: Sequence[NDArray[np.float32]], reference: NDArray[np.float32]) -> bool:
    """
    Compare la personne du défi à celle du token.

    @param empreintes - empreintes des photos du défi
    @param reference - empreinte du token
    @returns True si chaque photo, même tournée, ressemble assez au token
    """
    return all(meme_personne(empreinte, reference) for empreinte in empreintes)
