"""
Dit en direct ce qui manque à une image pour servir de photo (T-22).

Mêmes contrôles et mêmes limites que l'analyse finale : une image jugée bonne ici ne sera pas
refusée ensuite pour sa position ou sa netteté. Ne calcule jamais l'empreinte de la personne.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 18:20
@ Description: Présence, distance, netteté et sens de la tête, sans identifier personne

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 21:34
"""
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from core.errors import ErrorCode
from core.logger import setup_logger
from services.adresse import chemin
from services.controle_image import ImageRefusee
from services.face_extractor import reperer_visage
from services.pose import TOURNE_MIN, rotation, sens
from services.qualite_visage import NETTETE_MIN, nettete

logger = setup_logger(__name__)

ADRESSE = "/face/guide"

type Probleme = Literal["absent", "plusieurs", "loin", "flou"]

# En dessous, la personne tient le téléphone trop loin : le visage perd ses détails
PART_MIN = 0.2

_PROBLEMES: dict[ErrorCode, Probleme] = {
    ErrorCode.NO_FACE_DETECTED: "absent",
    ErrorCode.MULTIPLE_FACES: "plusieurs",
    ErrorCode.FACE_TOO_SMALL: "loin",
}


@dataclass(frozen=True)
class Conseil:
    """Ce que la page doit dire à la personne."""

    # « absent », « plusieurs », « loin », « flou », ou None si l'image est bonne
    probleme: Probleme | None
    # « face », « gauche », « droite », ou None entre deux
    sens: Literal["face", "gauche", "droite"] | None = None
    # Part du mouvement faite : 1 quand la tête est assez tournée. Positif vers la gauche de la personne
    tourne: float = 0.0
    # 1 à la limite acceptée, plus si l'image est plus nette. Pour garder la meilleure de plusieurs images
    nettete: float = 0.0


def est_un_guide(scope: Mapping[str, Any]) -> bool:
    """@returns True pour une image à juger, comptée à part des autres demandes"""
    return chemin(scope) == ADRESSE


def guider(contenu: bytes) -> Conseil:
    """
    Juge une image de la caméra.

    @param contenu - fichier image déjà contrôlé
    @throws ImageRefusee si le fichier lui-même est inutilisable
    @throws RuntimeError si les modèles manquent ou tombent en panne
    """
    try:
        repere = reperer_visage(contenu)
    except ImageRefusee as e:
        if e.code in _PROBLEMES:
            return Conseil(_PROBLEMES[e.code])
        raise
    ecart, vu, finesse = rotation(repere.position), sens(repere.position), nettete(repere.redresse)
    # Des mesures seulement, en mode DEBUG : elles disent pourquoi un téléphone échoue, rien sur la personne
    mesures = {"nettete": round(finesse, 4), "part": round(repere.part, 2), "tourne": round((ecart or 0.0) / TOURNE_MIN, 2)}
    logger.debug("Image jugée", extra={"champs": mesures})
    probleme: Probleme | None = "loin" if repere.part < PART_MIN else "flou" if finesse < NETTETE_MIN else None
    return Conseil(probleme, vu.value if vu else None, round((ecart or 0.0) / TOURNE_MIN, 2), round(finesse / NETTETE_MIN, 2))
