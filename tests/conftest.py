"""
Configuration commune pour les tests.

L'application et le modèle ne sont importés qu'à la demande : les tests
rapides (`-m "not modele"`) ne chargent jamais le modèle.

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 22:05

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 11:15

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 16:18
"""
from __future__ import annotations

import logging
import os
from base64 import urlsafe_b64encode
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from tempfile import mkdtemp
from typing import TYPE_CHECKING

import cv2
import numpy as np
import pytest
from httpx import ASGITransport, AsyncClient

if TYPE_CHECKING:
    from tests.outils_cahier import Cahier

# Secrets propres aux tests, posés avant tout import de l'application :
# les tests ne lisent jamais ceux du .env, et passent sur une copie neuve du dépôt
os.environ.update(
    VISION_SECRET_PART1="secret-un-reserve-aux-tests-automatiques",
    VISAGE_CLE=urlsafe_b64encode(bytes(range(32))).rstrip(b"=").decode(),
    VISAGE_ACCES="",
    ENVIRONMENT="development",
    # Une base neuve par lancement : les tests ne touchent jamais celle de l'utilisateur
    BASE_DONNEES=f"{mkdtemp(prefix='cahier-tests-')}/cahiers.db",
)

# ============================================
# MODÈLE : chargé uniquement si le test le demande
# ============================================

@pytest.fixture(scope="session")
def modele_charge() -> None:
    """Charge les modèles de visage une seule fois pour toute la session."""
    # Import local : l'application lit sa configuration dès l'import
    from services.face_extractor import _get_model

    _get_model()


@pytest.fixture(autouse=True)
def interdire_modele_aux_tests_rapides(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Fait échouer un test sans marqueur `modele` qui utiliserait le modèle."""
    # Seuls les tests HTTP passent par l'application, donc par le modèle
    if "client" not in request.fixturenames or request.node.get_closest_marker("modele"):
        return

    def refuser() -> None:
        """Remplace le chargement du modèle par une erreur explicite."""
        raise RuntimeError("Test sans marqueur 'modele' : chargement du modèle interdit")

    monkeypatch.setattr("services.face_extractor._get_model", refuser)
    monkeypatch.setattr("cahier.lecture.photo.obtenir_moteur", refuser)
    monkeypatch.setattr("identite.lecture.obtenir_moteur", refuser)


@pytest.fixture(autouse=True)
def compteur_de_debit_neuf(request: pytest.FixtureRequest) -> None:
    """Remet le débit à zéro : tous les tests viennent de la même adresse et se bloqueraient entre eux."""
    if "client" in request.fixturenames:
        from app import DEBITS

        for debit in DEBITS:
            debit.vider()


class FauxModele:
    """Remplace les modèles de visage : trouve des visages de la largeur donnée, ou lève l'erreur fournie."""

    # Damier : très net, quel que soit le réglage
    DAMIER = np.kron(np.indices((28, 28)).sum(0) % 2, np.ones((4, 4))).astype(np.uint8) * 255

    def __init__(self, *largeurs, empreinte=None, redresse=None, erreur=None):
        """Prépare la réponse que donnera l'analyse."""
        self.largeurs = largeurs
        self.vecteur = np.arange(1, 129, dtype=np.float32) if empreinte is None else empreinte
        self.redresse = cv2.cvtColor(self.DAMIER, cv2.COLOR_GRAY2BGR) if redresse is None else redresse
        self.erreur = erreur
        self.empreintes = 0

    def detecter(self, image):
        """Imite la recherche des visages."""
        from services.face_extractor import Visage

        if self.erreur:
            raise self.erreur
        return [Visage(largeur, np.zeros(15, np.float32)) for largeur in self.largeurs]

    def redresser(self, image, visage):
        """Renvoie toujours le même visage redressé."""
        return self.redresse

    def empreinte(self, redresse):
        """Renvoie l'empreinte préparée, et compte les calculs."""
        self.empreintes += 1
        return self.vecteur


# ============================================
# FIXTURE : Client de Test Asynchrone
# ============================================

@pytest.fixture(scope="session")
async def client() -> AsyncIterator[AsyncClient]:
    """
    Client de test asynchrone pour l'application FastAPI.
    """
    # Import local, pour la même raison que dans modele_charge
    from app import app

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac


# ============================================
# FIXTURE : Images de Test
# ============================================

@pytest.fixture
def sample_image_path():
    """Chemin vers une image de test valide."""
    return "tests/fixtures/test_face.jpg"


@pytest.fixture
def sample_image_bytes(sample_image_path):
    """Lit les bytes d'une image de test."""
    with open(sample_image_path, "rb") as f:
        return f.read()


@pytest.fixture
def invalid_image_bytes():
    """Bytes invalides (pas une image)."""
    return b"Ceci n'est pas une image valide"


@pytest.fixture
def empty_image_bytes():
    """Bytes vides."""
    return b""


@pytest.fixture
def image_recompressee_bytes(sample_image_bytes: bytes) -> bytes:
    """Même photo recompressée en JPEG q90 : invisible à l'œil, octets différents."""
    image = cv2.imdecode(np.frombuffer(sample_image_bytes, np.uint8), cv2.IMREAD_COLOR)
    ok, encodee = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 90])
    # Un encodage raté fausserait le test qui utilise cette image
    if not ok:
        raise RuntimeError("Recompression de l'image de test impossible")
    return encodee.tobytes()


@pytest.fixture
def base_cahier(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Base des cahiers neuve, prête à servir. @returns son fichier"""
    from cahier.stockage import base
    from core.config import settings

    fichier = tmp_path / "donnees" / "cahiers.db"
    monkeypatch.setattr(settings, "BASE_DONNEES", str(fichier))
    base.preparer()
    yield fichier
    base._moteurs.pop(str(fichier)).dispose()


@pytest.fixture
async def cahier(client: AsyncClient, base_cahier: Path) -> Cahier:
    """@returns un cahier neuf, dans une base neuve"""
    from tests.outils_cahier import Cahier

    cree = (await client.post("/cahiers")).json()
    return Cahier(client, cree["id"], cree["cle"])


@pytest.fixture
def lignes(client: AsyncClient) -> Iterator[list[str]]:
    """Journaux écrits pendant le test, tels qu'ils sortent de l'API."""
    from core.logger import FormatJson

    recues: list[str] = []

    class Memoire(logging.Handler):
        """Garde chaque ligne mise en forme."""

        def emit(self, record: logging.LogRecord) -> None:
            """Met la ligne en forme aussitôt, comme le ferait la vraie sortie."""
            recues.append(self.format(record))

    memoire = Memoire()
    memoire.setFormatter(FormatJson())
    # Seulement nos journaux : pas ceux de httpx, qui écrit l'adresse appelée par le test
    memoire.addFilter(lambda record: not record.name.startswith("httpx"))
    logging.getLogger().addHandler(memoire)
    yield recues
    logging.getLogger().removeHandler(memoire)
