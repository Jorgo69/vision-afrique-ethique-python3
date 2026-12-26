"""
Configuration commune pour les tests.

L'application et le modèle ne sont importés qu'à la demande : les tests
rapides (`-m "not modele"`) ne chargent jamais le modèle.

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 22:05
"""
import os
from collections.abc import AsyncIterator

import cv2
import numpy as np
import pytest
from httpx import ASGITransport, AsyncClient

# Secrets propres aux tests, posés avant tout import de l'application :
# les tests ne lisent jamais ceux du .env, et passent sur une copie neuve du dépôt
os.environ.update(
    VISION_SECRET_PART1="secret-un-reserve-aux-tests-automatiques",
    VISION_SECRET_PART2="secret-deux-reserve-aux-tests-automatiques",
    ENVIRONMENT="development",
)

# ============================================
# MODÈLE : chargé uniquement si le test le demande
# ============================================

@pytest.fixture(scope="session")
def modele_charge() -> None:
    """Charge le modèle InsightFace une seule fois pour toute la session."""
    # Import local : importer insightface est lent, les tests rapides s'en passent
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


@pytest.fixture(autouse=True)
def compteur_de_debit_neuf(request: pytest.FixtureRequest) -> None:
    """Remet le débit à zéro : tous les tests viennent de la même adresse et se bloqueraient entre eux."""
    if "client" in request.fixturenames:
        from app import DEBITS

        for debit in DEBITS:
            debit.vider()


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
