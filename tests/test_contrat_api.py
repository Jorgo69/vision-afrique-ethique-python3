"""
Non-régression du contrat HTTP des routes visage, avec un faux modèle rapide.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 13:01
@ Description: Fige les statuts et codes d'erreur de tokenize et match

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 18:30

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 08:57
"""
import cv2
import numpy as np
import pytest

from tests.conftest import FauxModele

ROUTES = ["/face/tokenize", "/face/match"]
# Bon préfixe : /match doit dépasser le contrôle du token pour atteindre l'image
TOKEN = {"token_reference": "$argon2id$quelconque"}


@pytest.fixture
def installer(client, monkeypatch):
    """Renvoie une fonction qui installe un faux modèle, ou un chargement en panne."""

    def _installer(modele=None):
        """Sans modèle fourni, le chargement échoue comme si les poids manquaient."""

        def charger():
            """Remplace le chargement réel."""
            if modele is None:
                raise RuntimeError("modèle absent")
            return modele

        monkeypatch.setattr("services.face_extractor._get_model", charger)

    return _installer


@pytest.fixture
def visage():
    """Faux modèle qui trouve un visage utilisable."""
    return FauxModele(120)


async def envoyer(client, route, contenu, type_mime="image/jpeg", data=TOKEN):
    """Envoie une image à une route et renvoie la réponse."""
    return await client.post(route, files={"image": ("a.jpg", contenu, type_mime)}, data=data)


def code(response):
    """Extrait le code d'erreur standard d'une réponse."""
    return response.json()["detail"]["error"]["code"]


@pytest.mark.parametrize("route", ROUTES)
@pytest.mark.parametrize(
    ("contenu", "type_mime", "attendu"),
    [
        (b"", "image/jpeg", "IMAGE_CORRUPTED"),
        (b"pas une image", "image/jpeg", "IMAGE_CORRUPTED"),
        (b"x", "text/plain", "INVALID_IMAGE_FORMAT"),
        (b"x" * (10 * 1024 * 1024 + 1), "image/jpeg", "IMAGE_TOO_LARGE"),
        (cv2.imencode(".jpg", np.zeros((50, 50, 3), np.uint8))[1].tobytes(), "image/jpeg", "IMAGE_TOO_SMALL"),
    ],
    ids=["vide", "corrompue", "type", "trop-lourde", "trop-petite"],
)
async def test_images_refusees(client, installer, route, contenu, type_mime, attendu):
    """Chaque route refuse une mauvaise image avec le même code."""
    installer(FauxModele())
    response = await envoyer(client, route, contenu, type_mime)
    assert (response.status_code, code(response)) == (400, attendu)


@pytest.mark.parametrize("route", ROUTES)
@pytest.mark.parametrize(
    ("modele", "statut", "attendu"),
    [
        (FauxModele(), 400, "NO_FACE_DETECTED"),
        (None, 500, "MODEL_NOT_LOADED"),
        (FauxModele(erreur=OSError("panne")), 500, "MODEL_NOT_LOADED"),
    ],
    ids=["sans-visage", "modele-absent", "analyse-en-panne"],
)
async def test_erreurs_analyse(client, installer, sample_image_bytes, route, modele, statut, attendu):
    """Chaque route traduit les échecs d'analyse avec le même code, sans détail interne."""
    installer(modele)
    response = await envoyer(client, route, sample_image_bytes)
    assert (response.status_code, code(response)) == (statut, attendu)
    assert "panne" not in response.text


async def test_parcours_valide(client, installer, visage, sample_image_bytes):
    """tokenize puis match répondent avec les bons champs, sans âge, genre ni empreinte (D-043)."""
    installer(visage)

    jeton = (await envoyer(client, "/face/tokenize", sample_image_bytes)).json()
    assert set(jeton) == {"status", "token"}
    assert jeton["token"].startswith("$argon2id$")

    accord = await envoyer(
        client, "/face/match", sample_image_bytes, data={"token_reference": jeton["token"]}
    )
    assert accord.json()["match_found"] is True

    refus = await envoyer(client, "/face/match", sample_image_bytes)
    assert refus.json()["match_found"] is False


@pytest.mark.parametrize("route", ROUTES)
@pytest.mark.parametrize(
    "vecteur",
    [np.full(128, np.nan, np.float32), np.zeros(128, np.float32), None],
    ids=["illisible", "nul", "absent"],
)
async def test_empreinte_inutilisable(client, installer, sample_image_bytes, route, vecteur):
    """Une empreinte inutilisable donne une erreur standard, au lieu d'un token qui ne vaut rien."""
    modele = FauxModele(120)
    modele.vecteur = vecteur
    installer(modele)
    response = await envoyer(client, route, sample_image_bytes)
    assert (response.status_code, code(response)) == (500, "EXTRACTION_FAILED")


@pytest.mark.parametrize("route", ROUTES)
@pytest.mark.parametrize(
    ("modele", "attendu"),
    [
        (FauxModele(120, 120), "MULTIPLE_FACES"),
        # Même un visage minuscule au fond : on ne saurait pas de qui est l'empreinte
        (FauxModele(120, 12), "MULTIPLE_FACES"),
        (FauxModele(39.9), "FACE_TOO_SMALL"),
        (FauxModele(120, redresse=np.full((112, 112, 3), 90, np.uint8)), "FACE_BLURRY"),
    ],
    ids=["deux", "passant", "petit", "flou"],
)
async def test_visages_refuses(client, installer, sample_image_bytes, route, modele, attendu):
    """Chaque refus a son code et un conseil, et aucune empreinte n'est calculée."""
    installer(modele)
    response = await envoyer(client, route, sample_image_bytes)
    assert (response.status_code, code(response)) == (400, attendu)
    assert response.json()["detail"]["error"]["details"]
    assert modele.empreintes == 0


async def test_extract_retiree(client, installer, visage, sample_image_bytes):
    """/face/extract renvoyait l'empreinte brute : elle n'existe plus, ni dans la documentation (D-043)."""
    installer(visage)
    assert (await envoyer(client, "/face/extract", sample_image_bytes)).status_code == 404
    documentation = (await client.get("/openapi.json")).text.lower()
    for retire in ("/face/extract", "gender", "genre", "\"age\"", "embedding", "insightface"):
        assert retire not in documentation


@pytest.mark.parametrize(
    ("route", "fonction", "statut", "attendu"),
    [
        ("/face/tokenize", "hash_embedding", 500, "HASHING_FAILED"),
        ("/face/match", "verify_token", 422, "INVALID_TOKEN_FORMAT"),
    ],
)
async def test_hachage_en_panne(
    client, installer, visage, sample_image_bytes, monkeypatch, route, fonction, statut, attendu
):
    """Une panne du hachage ou de la vérification donne son propre code d'erreur."""

    def en_panne(*args):
        """Remplace le calcul Argon2."""
        raise RuntimeError("panne")

    installer(visage)
    monkeypatch.setattr(f"api.endpoints.face.{fonction}", en_panne)
    response = await envoyer(client, route, sample_image_bytes)
    assert (response.status_code, code(response)) == (statut, attendu)
    assert "panne" not in response.text


@pytest.mark.parametrize("fin", ["", "abime", "é", "\0", "A" * 10_000], ids=["vide", "abime", "accent", "nul", "long"])
async def test_token_abime_sans_erreur(client, installer, visage, sample_image_bytes, fin):
    """Un token abîmé qui commence bien ne correspond à personne, sans erreur."""
    installer(visage)
    response = await envoyer(client, "/face/match", sample_image_bytes, data={"token_reference": "$argon2id$" + fin})
    assert (response.status_code, response.json()["match_found"]) == (200, False)


async def test_token_controle_avant_image(client, installer):
    """Avec un token et une image mauvais, l'erreur du token passe en premier."""
    installer(None)
    response = await envoyer(client, "/face/match", b"", data={"token_reference": "abc"})
    assert (response.status_code, code(response)) == (400, "INVALID_TOKEN_FORMAT")
