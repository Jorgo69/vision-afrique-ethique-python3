"""
Dit en direct ce qui manque à une image pour servir de photo (T-22).

Mêmes contrôles et mêmes limites que l'analyse finale : une image jugée bonne ici ne sera pas
refusée ensuite pour sa position ou sa netteté. Ne calcule jamais l'empreinte de la personne.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 18:20
@ Description: Présence, distance, netteté et sens de la tête, sans identifier personne
"""
from dataclasses import dataclass

from core.errors import ErrorCode
from services.controle_image import ImageRefusee
from services.face_extractor import reperer_visage
from services.pose import TOURNE_MIN, rotation, sens
from services.qualite_visage import NETTETE_MIN, nettete

# En dessous, la personne tient le téléphone trop loin : le visage perd ses détails
PART_MIN = 0.2

_PROBLEMES = {
    ErrorCode.NO_FACE_DETECTED: "absent",
    ErrorCode.MULTIPLE_FACES: "plusieurs",
    ErrorCode.FACE_TOO_SMALL: "loin",
}


@dataclass(frozen=True)
class Conseil:
    """Ce que la page doit dire à la personne."""

    # « absent », « plusieurs », « loin », « flou », ou None si l'image est bonne
    probleme: str | None
    # « face », « gauche », « droite », ou None entre deux
    sens: str | None = None
    # Part du mouvement faite : 1 quand la tête est assez tournée. Positif vers la gauche de la personne
    tourne: float = 0.0
    # Pour comprendre les refus pendant les essais
    nettete: float = 0.0
    part: float = 0.0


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
    probleme = "loin" if repere.part < PART_MIN else "flou" if finesse < NETTETE_MIN else None
    return Conseil(
        probleme,
        vu.value if vu else None,
        round((ecart or 0.0) / TOURNE_MIN, 2),
        round(finesse, 4),
        round(repere.part, 2),
    )
