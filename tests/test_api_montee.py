"""
L'API servie sous une autre adresse garde les mêmes limites (E-022).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 18:02
@ Description: Application montée sous /api, comme dans la page de capture ou un autre projet
"""
import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import DEBITS, app, creations
from core.config import settings
from services.adresse import chemin


@pytest.fixture
def montee() -> TestClient:
    """@returns un client de l'API servie sous /api par une autre application"""
    for debit in DEBITS:
        debit.vider()
    hote = FastAPI()
    hote.mount("/api", app)
    return TestClient(hote)


@pytest.mark.parametrize(
    ("adresse", "racine", "attendu"),
    [
        ("/face/verifier", "", "/face/verifier"),
        ("/api/face/verifier", "/api", "/face/verifier"),
        ("/api", "/api", "/"),
        # Un intermédiaire peut avoir déjà retiré le début
        ("/face/verifier", "/api", "/face/verifier"),
        # Un début seulement ressemblant n'est pas la racine
        ("/apiculture", "/api", "/apiculture"),
        ("/api/health", "/api/", "/health"),
    ],
)
def test_chemin(adresse: str, racine: str, attendu: str) -> None:
    """L'adresse vue par l'API ne dépend pas de l'endroit où elle est servie."""
    assert chemin({"path": adresse, "root_path": racine}) == attendu


@pytest.mark.parametrize("route", ["/face/verifier", "/face/enregistrer", "/identite/verifier"])
def test_photos_acceptees(montee: TestClient, route: str) -> None:
    """Des photos de plus de 256 Ko arrivent jusqu'à la route, qui refuse ici un défi faux."""
    photos = [("photos", (f"{i}.jpg", b"\xff\xd8\xff" + bytes(300_000), "image/jpeg")) for i in range(4)]
    reponse = montee.post(f"/api{route}", data={"challenge": "faux"}, files=photos)
    assert reponse.status_code in (400, 401, 422), reponse.text
    assert reponse.json()["detail"] != "REQUEST_TOO_LARGE" and "REQUEST_TOO_LARGE" not in reponse.text


def test_photos_trop_lourdes_refusees(montee: TestClient) -> None:
    """La limite des photos s'applique toujours."""
    reponse = montee.post("/api/face/verifier", content=bytes(12 * 1024 * 1024))
    assert (reponse.status_code, reponse.json()["detail"]["error"]["code"]) == (400, "IMAGE_TOO_LARGE")


def test_textes_trop_lourds_refuses(montee: TestClient) -> None:
    """La limite des textes aussi."""
    assert montee.post("/api/cahiers", content=bytes(300_000)).status_code == 413


def test_creation_d_appareils_limitee(montee: TestClient) -> None:
    """Changer d'appareil sans arrêt reste impossible."""
    assert creations in DEBITS
    statuts = [montee.post("/api/appareils").status_code for _ in range(settings.APPAREILS_PAR_HEURE + 1)]
    assert statuts == [201] * settings.APPAREILS_PAR_HEURE + [429]


def test_surveillance_et_page_libres(montee: TestClient) -> None:
    """La surveillance et les fichiers de la page ne comptent pas dans la limite de l'appelant."""
    for _ in range(settings.DEBIT_PAR_MINUTE + 5):
        assert montee.get("/api/health").status_code == 200
        assert montee.get("/api/application/").status_code == 200


def test_numero_faux_remplacable(montee: TestClient) -> None:
    """Un appareil au numéro devenu faux peut en demander un autre."""
    faux = {"X-Device-ID": "faux"}
    assert montee.post("/api/face/defis", headers=faux).status_code == 401
    assert montee.post("/api/appareils", headers=faux).status_code == 201


def test_route_nommee_dans_les_journaux(montee: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    """Une demande refusée tôt garde le nom de sa route."""
    journal = logging.getLogger("services.suivi")
    journal.addHandler(caplog.handler)
    try:
        montee.post("/api/face/verifier", content=bytes(12 * 1024 * 1024))
    finally:
        journal.removeHandler(caplog.handler)
    assert {getattr(r, "champs", {}).get("route") for r in caplog.records} == {"/face/verifier"}
