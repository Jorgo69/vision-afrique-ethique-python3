"""
Lecture précise d'une page, avec LightOn OCR 2 (D-066).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 16:56
@ Description: Deux à trois minutes par page : toujours en arrière-plan
"""
from PIL import Image

from cahier.lecture.llama import LectureImpossible, demander, serveur
from core.errors import ErrorCode
from core.logger import setup_logger
from services.choix_lecture import MODELE_PRECIS, VISION_PRECISE, moteur_precis
from services.controle_image import ImageRefusee
from services.modeles import DOSSIER

logger = setup_logger(__name__)

# Mesuré : 6 % de lettres fausses à cette taille, 5 % en taille double mais deux fois plus long (D-064)
COTE = 896


def lire_precisement(image: Image.Image) -> list[str]:
    """
    @param image - photo droite : ce modèle ne redresse pas une page couchée
    @returns les lignes de la page
    @throws ImageRefusee si le modèle n'y arrive pas. Le commerçant peut alors saisir la page
    """
    try:
        with serveur(moteur_precis(), DOSSIER / MODELE_PRECIS.nom, DOSSIER / VISION_PRECISE.nom) as port:
            return [propre for ligne in demander(port, image, COTE).split("\n") if (propre := ligne.strip())]
    except LectureImpossible as e:
        logger.warning("Lecture précise impossible", extra={"champs": {"panne": str(e)}})
        raise ImageRefusee(ErrorCode.READING_FAILED) from None
