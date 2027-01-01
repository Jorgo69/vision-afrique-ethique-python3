"""
Conseils donnés en direct devant la caméra (T-22).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 18:24
@ Description: Une image jugée bonne est acceptée par l'analyse, une mauvaise est expliquée
"""
from pathlib import Path

import cv2
import numpy as np
import pytest

from core.errors import ErrorCode
from services.controle_image import ImageRefusee
from services.face_extractor import analyser_visage
from services.guide import guider

pytestmark = pytest.mark.modele
PHOTOS = Path(__file__).parent / "fixtures"


def _jpeg(image: np.ndarray) -> bytes:
    """@returns l'image en JPEG"""
    return cv2.imencode(".jpg", image)[1].tobytes()


@pytest.fixture(scope="module")
def visage() -> np.ndarray:
    """@returns une photo avec un seul visage, de face"""
    image = cv2.imread(str(PHOTOS / "test_face.jpg"))
    assert image is not None
    return image


def test_bonne_image(visage: np.ndarray) -> None:
    """Jugée bonne, et acceptée par l'analyse finale."""
    conseil = guider(_jpeg(visage))
    assert (conseil.probleme, conseil.sens) == (None, "face")
    analyser_visage(_jpeg(visage))


def test_miroir_inverse_le_sens(visage: np.ndarray) -> None:
    """Une tête vue dans un miroir tourne de l'autre côté."""
    droit, miroir = guider(_jpeg(visage)).tourne, guider(_jpeg(cv2.flip(visage, 1))).tourne
    assert droit != 0 and droit * miroir < 0


def test_image_floue() -> None:
    """Dite floue, comme le ferait l'analyse finale."""
    contenu = (PHOTOS / "visage_flou.jpg").read_bytes()
    assert guider(contenu).probleme == "flou"
    with pytest.raises(ImageRefusee) as refus:
        analyser_visage(contenu)
    assert refus.value.code is ErrorCode.FACE_BLURRY


def test_personne_ou_plusieurs() -> None:
    """Sans visage, ou avec deux, la page sait quoi dire."""
    assert guider(_jpeg(np.full((400, 300, 3), 120, np.uint8))).probleme == "absent"
    assert guider((PHOTOS / "deux_visages.jpg").read_bytes()).probleme == "plusieurs"


def test_visage_trop_loin(visage: np.ndarray) -> None:
    """Un visage qui occupe peu de place demande d'approcher le téléphone."""
    haut, large = visage.shape[:2]
    assert guider(_jpeg(cv2.copyMakeBorder(visage, haut, haut, 3 * large, 3 * large, cv2.BORDER_CONSTANT))).probleme == "loin"


def test_fichier_illisible() -> None:
    """Un faux fichier n'est pas un visage absent : l'erreur reste une erreur."""
    with pytest.raises(ImageRefusee):
        guider(b"pas une image")
