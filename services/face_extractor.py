"""
Calcule l'empreinte du visage d'une photo : YuNet le trouve, SFace le décrit (D-046).
Les modèles sont chargés à la première demande, pour économiser la mémoire au démarrage.

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 23:11

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 09:58

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 18:20
"""

import threading
from dataclasses import dataclass
from typing import Protocol

import cv2
import numpy as np
from cv2.typing import MatLike
from numpy.typing import NDArray

from core.config import settings
from core.errors import ErrorCode
from core.logger import setup_logger
from services.controle_image import ImageRefusee
from services.modeles import SFACE, YUNET, verifier
from services.portrait import trouver_portrait
from services.qualite_visage import controler_nettete, controler_visages, portrait_principal

logger = setup_logger(__name__)

# YuNet cherche dans une copie réduite : plus rapide, et les très gros plans restent trouvés
COTE_RECHERCHE = 640
# Certitude minimale pour compter un visage. Assez basse pour voir aussi les passants (D-047)
CERTITUDE_MIN = 0.7
# Largeur de visage au-delà de laquelle réduire la photo avant de la redresser en 112 x 112
LARGEUR_UTILE = 224
COTE_MIN = 200


@dataclass(frozen=True)
class Visage:
    """Visage trouvé, en pixels de la photo d'origine."""

    largeur: float
    # Cadre, yeux, nez et bouche, dans l'ordre donné par YuNet
    position: NDArray[np.float32]


class ModeleVisage(Protocol):
    """Ce que l'analyse attend des modèles."""

    def detecter(self, image: MatLike) -> list[Visage]:
        """Trouve tous les visages."""
        ...

    def redresser(self, image: MatLike, visage: Visage) -> MatLike:
        """Extrait un visage droit, en 112 x 112."""
        ...

    def empreinte(self, redresse: MatLike) -> NDArray[np.float32]:
        """Décrit un visage redressé en 128 nombres."""
        ...


class YuNetSFace:
    """Les deux modèles d'OpenCV Zoo, exécutés par OpenCV."""

    def __init__(self) -> None:
        """
        Vérifie puis charge les fichiers.

        @throws ModeleRefuse si un fichier est absent ou modifié
        """
        self._yunet = cv2.FaceDetectorYN.create(str(verifier(YUNET)), "", (320, 320), CERTITUDE_MIN)
        self._sface = cv2.FaceRecognizerSF.create(str(verifier(SFACE)), "")
        # OpenCV garde l'image en cours dans le modèle : deux fils mélangeraient leurs visages
        self._verrou = threading.Lock()

    def detecter(self, image: MatLike) -> list[Visage]:
        """
        Trouve tous les visages.

        @param image - photo de n'importe quelle taille
        @returns les visages, sans ordre particulier
        """
        facteur = min(1.0, COTE_RECHERCHE / max(image.shape[:2]))
        copie = _reduire(image, facteur)
        with self._verrou:
            self._yunet.setInputSize((copie.shape[1], copie.shape[0]))
            _, trouves = self._yunet.detect(copie)
        if trouves is None:
            return []
        visages = []
        for ligne in trouves:
            position = np.array(ligne, np.float32)
            # Revenir aux pixels d'origine. La dernière valeur est la certitude, pas une position
            position[:14] /= facteur
            visages.append(Visage(float(position[2]), position))
        return visages

    def redresser(self, image: MatLike, visage: Visage) -> MatLike:
        """
        Met les yeux à l'horizontale et cadre le visage.

        @param image - photo d'origine, pour garder les détails d'un visage lointain
        @param visage - visage trouvé dans cette photo
        @returns une image de 112 x 112
        """
        # Réduire d'abord un très gros visage : passer d'un coup à 112 pixels abîmerait les détails
        facteur = min(1.0, LARGEUR_UTILE / visage.largeur)
        position = visage.position.copy()
        position[:14] *= facteur
        redresse: MatLike = self._sface.alignCrop(_reduire(image, facteur), position)
        return redresse

    def empreinte(self, redresse: MatLike) -> NDArray[np.float32]:
        """@returns 128 nombres qui décrivent le visage"""
        with self._verrou:
            return np.array(self._sface.feature(redresse)[0], np.float32)


def _reduire(image: MatLike, facteur: float) -> MatLike:
    """@returns l'image réduite, ou elle-même si le facteur vaut 1"""
    if facteur >= 1:
        return image
    reduite: MatLike = cv2.resize(image, None, fx=facteur, fy=facteur, interpolation=cv2.INTER_AREA)
    return reduite


# Modèles chargés à la première demande, puis gardés
MODELE: ModeleVisage | None = None
_VERROU_CHARGEMENT = threading.Lock()


def _get_model() -> ModeleVisage:
    """
    Donne les modèles, en les chargeant une seule fois.

    @returns les modèles prêts
    @throws ModeleRefuse si un fichier est absent ou modifié
    """
    global MODELE
    if MODELE is not None:
        return MODELE
    # Plusieurs premières demandes peuvent arriver ensemble : une seule charge, les autres attendent
    with _VERROU_CHARGEMENT:
        # Revérifier : les modèles ont pu être chargés pendant l'attente
        if MODELE is None:
            MODELE = YuNetSFace()
            logger.info("Modèles de visage chargés")
        return MODELE


@dataclass(frozen=True)
class Analyse:
    """Ce qu'une photo dit de son seul visage."""

    # 128 nombres, de longueur 1 : le produit de deux empreintes donne leur ressemblance
    empreinte: NDArray[np.float32]
    # Points du visage, pour lire le sens de la tête
    position: NDArray[np.float32]


def empreinte_du_visage(contenu: bytes) -> NDArray[np.float32]:
    """@returns l'empreinte seule. Mêmes refus que analyser_visage"""
    return analyser_visage(contenu).empreinte


@dataclass(frozen=True)
class Repere:
    """Le seul visage d'une photo, avant tout calcul sur la personne."""

    # Visage redressé, 112 x 112
    redresse: MatLike
    position: NDArray[np.float32]
    # Part de la largeur de la photo occupée par le visage
    part: float


def reperer_visage(contenu: bytes, piece: bool = False) -> Repere:
    """
    Trouve le seul visage d'une photo. Ne dit rien de sa netteté.

    @param contenu - fichier image déjà contrôlé
    @param piece - True pour le portrait d'une pièce d'identité, à côté de sa copie plus petite, dans n'importe quel sens
    @throws ImageRefusee si la photo est inutilisable, avec la raison
    @throws RuntimeError si les modèles manquent ou tombent en panne
    """
    modele = _get_model()

    # imdecode remet aussi droite une photo que le téléphone a enregistrée couchée
    try:
        image = cv2.imdecode(np.frombuffer(contenu, np.uint8), cv2.IMREAD_COLOR)
    except cv2.error as e:
        raise ImageRefusee(ErrorCode.IMAGE_CORRUPTED) from e
    if image is None:
        raise ImageRefusee(ErrorCode.IMAGE_CORRUPTED)
    if min(image.shape[:2]) < COTE_MIN:
        raise ImageRefusee(ErrorCode.IMAGE_TOO_SMALL)

    try:
        if piece:
            image, visage = trouver_portrait(image, modele.detecter, portrait_principal)
        else:
            visages = modele.detecter(image)
    except ImageRefusee:
        raise
    except Exception as e:
        logger.error("Recherche de visage en panne", exc_info=True)
        raise RuntimeError("FACE_DETECTION_FAILED") from e

    # Tout refuser avant le calcul de l'empreinte, qui prend le plus de temps
    if not piece:
        controler_visages([v.largeur for v in visages])
        visage = visages[0]
    return Repere(modele.redresser(image, visage), visage.position, visage.largeur / image.shape[1])


def analyser_visage(contenu: bytes, piece: bool = False) -> Analyse:
    """
    Trouve et décrit le seul visage d'une photo.

    @param contenu - fichier image déjà contrôlé
    @param piece - comme pour reperer_visage
    @returns son empreinte et la position de ses points
    @throws ImageRefusee si la photo est inutilisable ou floue, avec la raison
    @throws RuntimeError si les modèles manquent ou tombent en panne
    @throws ValueError si l'empreinte calculée n'a pas de sens
    """
    repere = reperer_visage(contenu, piece)
    controler_nettete(repere.redresse)

    empreinte = np.asarray(_get_model().empreinte(repere.redresse), np.float32)
    longueur = float(np.linalg.norm(empreinte))
    # Une empreinte vide ou illisible donnerait un token qui ne représente personne
    if not np.isfinite(longueur) or longueur == 0:
        raise ValueError("Empreinte inutilisable")

    # Rien sur la personne ici : relié à une demande ou un appareil, cela la décrirait
    logger.info("Visage analysé")
    return Analyse(empreinte / longueur, repere.position)


def preload_model() -> None:
    """
    Prépare les modèles au démarrage : vérifiés toujours, chargés seulement si LAZY_LOAD_MODEL vaut False.

    @throws ModeleRefuse si un fichier est absent ou modifié
    """
    if settings.LAZY_LOAD_MODEL:
        # Vérifier dès maintenant : la première personne n'a pas à découvrir une installation ratée
        for fichier in (YUNET, SFACE):
            verifier(fichier)
        logger.info("Modèles vérifiés, chargés à la première demande")
    else:
        _get_model()
