"""
Conseils donnés en direct devant la caméra (T-22).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 18:24
@ Description: Une image jugée bonne est acceptée par l'analyse, une mauvaise est expliquée

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 20:50
"""
import logging
from pathlib import Path

import cv2
import numpy as np
import pytest
from httpx import AsyncClient, Response

from core.config import settings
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


def test_nettete_comparable(visage: np.ndarray) -> None:
    """La plus nette a la plus haute note, et 1 est la limite acceptée."""
    nette, douce = (guider(_jpeg(image)).nettete for image in (visage, cv2.GaussianBlur(visage, (0, 0), 1.5)))
    assert nette > douce
    assert guider((PHOTOS / "visage_flou.jpg").read_bytes()).nettete < 1 <= nette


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


async def envoyer(client: AsyncClient, contenu: bytes, **entetes: str) -> Response:
    """@returns la réponse de l'API pour une image"""
    return await client.post("/face/guide", files={"photo": ("a.jpg", contenu, "image/jpeg")}, headers=entetes)


async def test_route(client: AsyncClient, visage: np.ndarray) -> None:
    """La route donne le même avis, et rien d'autre sur la personne."""
    reponse = await envoyer(client, _jpeg(visage))
    assert reponse.status_code == 200
    assert reponse.json().keys() == {"problem", "direction", "turn", "sharpness"}
    assert (reponse.json()["problem"], reponse.json()["direction"]) == (None, "face")


@pytest.mark.parametrize(("contenu", "code"), [(b"faux", "IMAGE_CORRUPTED"), (bytes(2 * 1024 * 1024 + 1), "IMAGE_TOO_LARGE")])
async def test_route_refuse(client: AsyncClient, contenu: bytes, code: str) -> None:
    """Un faux fichier ou une image trop lourde sont refusés avec le format d'erreur habituel."""
    reponse = await envoyer(client, contenu)
    assert (reponse.status_code, reponse.json()["detail"]["error"]["code"]) == (400, code)


async def test_limites_a_part(client: AsyncClient) -> None:
    """Le guidage n'use pas les demandes du défi, et il a sa propre fin."""
    statuts = [(await envoyer(client, b"faux")).status_code for _ in range(settings.GUIDE_PAR_MINUTE + 1)]
    assert statuts == [400] * settings.GUIDE_PAR_MINUTE + [429]
    # Une limite atteinte d'un côté ne bloque pas l'autre
    assert (await client.post("/face/defis")).status_code == 201


async def test_limite_par_adresse(client: AsyncClient) -> None:
    """Changer d'appareil ne donne pas un guidage sans fin."""
    appareils = [(await client.post("/appareils")).json()["device_id"] for _ in range(4)]
    statuts = [(await envoyer(client, b"faux", **{"X-Device-ID": appareils[i % 4]})).status_code for i in range(settings.GUIDE_PAR_MINUTE_ADRESSE + 1)]
    assert statuts == [400] * settings.GUIDE_PAR_MINUTE_ADRESSE + [429]


async def test_journal_discret(client: AsyncClient, visage: np.ndarray, caplog: pytest.LogCaptureFixture) -> None:
    """Une image bien jugée n'écrit pas de ligne visible, un refus oui."""
    journal = logging.getLogger("services.suivi")
    journal.addHandler(caplog.handler)
    try:
        await envoyer(client, _jpeg(visage))
        assert not [r for r in caplog.records if r.name == journal.name and r.levelno >= logging.INFO]
        await envoyer(client, b"faux")
        assert [r for r in caplog.records if r.name == journal.name and r.levelno >= logging.INFO]
    finally:
        journal.removeHandler(caplog.handler)
