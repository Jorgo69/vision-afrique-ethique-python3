"""
Numéro de demande et journaux sans donnée personnelle (D-037).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 23:10
@ Description: X-Request-ID sur toutes les réponses, journaux JSON, pannes inattendues
"""
import asyncio
import json
import logging
import time
import uuid
from types import SimpleNamespace

import numpy as np
import pytest
from httpx import ASGITransport, AsyncClient

ENTETE = "x-request-id"


@pytest.fixture
def lignes(client):
    """Journaux écrits pendant le test, tels qu'ils sortent de l'API."""
    from core.logger import FormatJson

    recues: list[str] = []

    class Memoire(logging.Handler):
        """Garde chaque ligne mise en forme."""

        def emit(self, record):
            """Met la ligne en forme aussitôt, comme le ferait la vraie sortie."""
            recues.append(self.format(record))

    memoire = Memoire()
    memoire.setFormatter(FormatJson())
    # Seulement nos journaux : pas ceux de httpx, qui écrit l'adresse appelée par le test
    memoire.addFilter(lambda record: not record.name.startswith("httpx"))
    logging.getLogger().addHandler(memoire)
    yield recues
    logging.getLogger().removeHandler(memoire)


@pytest.fixture
def modele(client, monkeypatch):
    """Installe un faux modèle qui trouve un visage reconnaissable dans les journaux."""

    class Visage:
        """Âge et empreinte faciles à chercher."""

        age, gender, embedding = 47, 1, np.full(512, 0.123456, np.float32)

    class Modele:
        """Trouve toujours ce visage."""

        def get(self, img):
            """Imite l'analyse."""
            return [Visage()]

    monkeypatch.setattr("services.face_extractor._get_model", Modele)


def fins(lignes):
    """Renvoie les lignes de fin de demande."""
    return [ligne for ligne in map(json.loads, lignes) if "statut" in ligne]


async def envoyer(client, contenu, route="/face/extract", **options):
    """Envoie une image."""
    return await client.post(route, files={"image": ("a.jpg", contenu, "image/jpeg")}, **options)


async def test_numero_sur_toutes_les_reponses(client, modele, sample_image_bytes):
    """Réussie, refusée, inconnue ou bloquée : chaque réponse a son propre numéro."""
    reponses = [
        await envoyer(client, sample_image_bytes),
        await envoyer(client, b"pas une image"),
        await client.post("/face/extract"),
        await client.get("/health"),
        await client.get("/inconnue"),
        await client.post("/face/extract", content=b"x", headers={"content-length": "99999999"}),
    ]
    reponses += [await client.get("/face/extract") for _ in range(30)]
    assert [r.status_code for r in reponses[:6]] == [200, 400, 422, 200, 404, 400]
    assert reponses[-1].status_code == 429
    numeros = [r.headers.get_list(ENTETE) for r in reponses]
    # Un seul en-tête par réponse, une vraie forme d'UUID, aucun doublon
    assert all(len(n) == 1 and uuid.UUID(n[0]) for n in numeros)
    assert len({n[0] for n in numeros}) == len(reponses)


async def test_numero_present_dans_le_fil_d_analyse(client, modele, lignes, sample_image_bytes):
    """Deux analyses simultanées gardent chacune leur numéro, alors qu'elles tournent dans un autre fil."""
    reponses = await asyncio.gather(*(envoyer(client, sample_image_bytes) for _ in range(2)))
    analyses = [x["demande"] for x in map(json.loads, lignes) if x["source"] == "services.face_extractor"]
    assert sorted(analyses) == sorted(r.headers[ENTETE] for r in reponses)


async def test_ligne_de_fin_utile(client, lignes):
    """La ligne dit quoi, quel résultat, pourquoi et en combien de temps."""
    debut = time.perf_counter()
    reponse = await envoyer(client, b"pas une image")
    ecoule = (time.perf_counter() - debut) * 1000
    (fin,) = fins(lignes)
    duree = fin.pop("duree_ms")
    assert isinstance(duree, int) and 0 <= duree <= ecoule + 1
    assert fin.pop("date")
    assert fin == {
        "niveau": "INFO",
        "source": "services.suivi",
        "demande": reponse.headers[ENTETE],
        "appareil": None,
        "message": "Demande terminée",
        "methode": "POST",
        "route": "/face/extract",
        "statut": 400,
        "code": "IMAGE_CORRUPTED",
    }


async def test_demande_bloquee_garde_sa_route(client, lignes):
    """Un refus pour débit arrive avant le choix de la route, qui reste pourtant utile à connaître."""
    for _ in range(31):
        await client.get("/face/tokenize")
    assert (fins(lignes)[-1]["route"], fins(lignes)[-1]["code"]) == ("/face/tokenize", "TOO_MANY_REQUESTS")


@pytest.mark.parametrize("sante", ["/", "/health"])
async def test_surveillance_discrete(client, lignes, sante):
    """La surveillance appelle ces routes sans arrêt : elles ne remplissent pas les journaux de production."""
    await client.get(sante)
    assert fins(lignes)[0]["niveau"] == "DEBUG"


async def test_rien_de_personnel_dans_les_journaux(client, modele, lignes, sample_image_bytes):
    """Après un parcours complet : ni âge, ni genre, ni token, ni empreinte, ni adresse, ni nom de fichier."""
    token = (await envoyer(client, sample_image_bytes, "/face/tokenize")).json()["token"]
    await envoyer(client, sample_image_bytes)
    await envoyer(client, sample_image_bytes, "/face/match", data={"token_reference": token})
    texte = "\n".join(lignes).lower()
    assert len(fins(lignes)) == 3
    for interdit in ("47", "âge", "genre", "gender", "argon2", "0.1234", "127.0.0.1", "a.jpg"):
        # Une durée ou un numéro peut contenir 47 par hasard : ne chercher les nombres que dans les messages
        messages = " ".join(json.loads(x)["message"] for x in lignes) if interdit == "47" else texte
        assert interdit not in messages


async def test_texte_de_l_appelant_jamais_journalise(client, lignes):
    """Un numéro imposé, une adresse ou une méthode piégés ne passent ni dans la réponse ni dans les journaux."""
    piege = "FAUX-NUMERO"
    reponse = await client.request(piege, f"/{piege}%0a?nom={piege}", headers={ENTETE: piege})
    assert piege not in reponse.headers[ENTETE]
    assert piege not in "".join(lignes)
    assert (fins(lignes)[0]["route"], fins(lignes)[0]["methode"]) == ("inconnue", "AUTRE")


def test_route_a_parametre_sans_sa_valeur():
    """Pour /cahier/{numero}, le journal garde le modèle et non le numéro demandé."""
    from services.suivi import _route

    assert _route({"path": "/cahier/123", "route": SimpleNamespace(path="/cahier/{numero}")}) == "/cahier/{numero}"


def test_une_entree_reste_une_seule_ligne():
    """Un retour à la ligne dans un message ne permet pas de fabriquer une fausse entrée."""
    from core.logger import FormatJson

    ligne = FormatJson().format(logging.LogRecord("x", logging.INFO, "", 0, "vrai\n{faux}", None, None))
    assert "\n" not in ligne and json.loads(ligne)["message"] == "vrai\n{faux}"


async def test_panne_inattendue(client, monkeypatch, lignes):
    """Une panne imprévue donne une réponse standard avec numéro, et sa cause seulement dans les journaux."""

    def tomber():
        """Panne hors de tout contrôle prévu."""
        raise KeyError("detail-interne")

    monkeypatch.setattr("api.endpoints.face.place_d_analyse", tomber)
    from app import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as autre:
        reponse = await envoyer(autre, b"x")
    assert (reponse.status_code, reponse.json()["detail"]["error"]["code"]) == (500, "INTERNAL_ERROR")
    assert uuid.UUID(reponse.headers[ENTETE])
    assert "detail-interne" not in reponse.text and "KeyError" not in reponse.text

    (panne,) = [x for x in map(json.loads, lignes) if x["niveau"] == "ERROR"]
    assert panne["demande"] == reponse.headers[ENTETE]
    assert panne["erreur"] == "KeyError" and any("tomber" in lieu for lieu in panne["lieu"])
    # Le texte d'une erreur peut contenir une donnée reçue : il n'est pas écrit
    assert "detail-interne" not in "".join(lignes)
