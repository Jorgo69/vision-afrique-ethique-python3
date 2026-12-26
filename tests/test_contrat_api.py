"""
Non-régression du contrat HTTP des trois routes, avec un faux modèle rapide.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 13:01
@ Description: Fige les statuts et codes d'erreur de extract, tokenize et match

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 18:30
"""
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

ROUTES = ["/face/extract", "/face/tokenize", "/face/match"]
# Bon préfixe : /match doit dépasser le contrôle du token pour atteindre l'image
TOKEN = {"token_reference": "$argon2id$quelconque"}


class FauxModele:
    """Remplace le modèle : renvoie les visages fournis, ou lève l'erreur fournie."""

    def __init__(self, visages=(), erreur=None):
        """Prépare la réponse que donnera l'analyse."""
        self.visages = list(visages)
        self.erreur = erreur

    def get(self, img):
        """Imite l'analyse d'une image."""
        if self.erreur:
            raise self.erreur
        return self.visages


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
    """Visage fabriqué, reproductible."""
    return SimpleNamespace(age=30, gender=0, embedding=np.arange(512, dtype=np.float32))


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
    """extract, tokenize puis match répondent avec les bons champs et les bons types."""
    installer(FauxModele([visage]))

    extrait = (await envoyer(client, "/face/extract", sample_image_bytes)).json()
    assert (extrait["age"], extrait["gender"], len(extrait["embedding"])) == (30, "F", 512)

    jeton = (await envoyer(client, "/face/tokenize", sample_image_bytes)).json()
    assert set(jeton) == {"status", "age", "gender", "token"}
    assert jeton["token"].startswith("$argon2id$")

    accord = await envoyer(
        client, "/face/match", sample_image_bytes, data={"token_reference": jeton["token"]}
    )
    assert accord.json()["match_found"] is True

    refus = await envoyer(client, "/face/match", sample_image_bytes)
    assert refus.json()["match_found"] is False


@pytest.mark.parametrize("route", ROUTES)
@pytest.mark.parametrize("defaut", [{"age": "illisible"}, {"embedding": None}], ids=["valeur", "attribut"])
async def test_visage_inutilisable(client, installer, visage, sample_image_bytes, route, defaut):
    """Un visage aux données inutilisables donne une erreur standard, sans détail interne."""
    vars(visage).update(defaut)
    installer(FauxModele([visage]))
    response = await envoyer(client, route, sample_image_bytes)
    assert (response.status_code, code(response)) == (500, "EXTRACTION_FAILED")
    assert "illisible" not in response.text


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

    installer(FauxModele([visage]))
    monkeypatch.setattr(f"api.endpoints.face.{fonction}", en_panne)
    response = await envoyer(client, route, sample_image_bytes)
    assert (response.status_code, code(response)) == (statut, attendu)
    assert "panne" not in response.text


@pytest.mark.parametrize("fin", ["", "abime", "é", "\0", "A" * 10_000], ids=["vide", "abime", "accent", "nul", "long"])
async def test_token_abime_sans_erreur(client, installer, visage, sample_image_bytes, fin):
    """Un token abîmé qui commence bien ne correspond à personne, sans erreur."""
    installer(FauxModele([visage]))
    response = await envoyer(client, "/face/match", sample_image_bytes, data={"token_reference": "$argon2id$" + fin})
    assert (response.status_code, response.json()["match_found"]) == (200, False)


async def test_token_controle_avant_image(client, installer):
    """Avec un token et une image mauvais, l'erreur du token passe en premier."""
    installer(None)
    response = await envoyer(client, "/face/match", b"", data={"token_reference": "abc"})
    assert (response.status_code, code(response)) == (400, "INVALID_TOKEN_FORMAT")
