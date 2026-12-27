"""
Numéro d'appareil signé (D-037).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 23:22
@ Description: Création, vérification, falsifications et présence dans les journaux

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 08:57
"""
import base64
import json
import logging
import os
import subprocess
import sys

import pytest
from hypothesis import given
from hypothesis import strategies as st

ENTETE = "X-Device-ID"


@pytest.fixture
def lignes(client):
    """Lignes de fin écrites pendant le test."""
    from core.logger import FormatJson

    recues: list[dict] = []

    class Memoire(logging.Handler):
        """Garde les lignes de fin de demande."""

        def emit(self, record):
            """Met en forme aussitôt, comme la vraie sortie."""
            recues.append(json.loads(self.format(record)))

    memoire = Memoire()
    memoire.setFormatter(FormatJson())
    suivi = logging.getLogger("services.suivi")
    suivi.addHandler(memoire)
    yield recues
    suivi.removeHandler(memoire)


async def creer(client):
    """Demande un numéro à l'API."""
    reponse = await client.post("/appareils")
    assert reponse.status_code == 201
    return reponse.json()["device_id"]


async def essayer(client, numero, chemin="/face/tokenize"):
    """Appelle une route avec ce numéro. GET suffit : 405 veut dire que le numéro est passé."""
    reponse = await client.get(chemin, headers={ENTETE: numero})
    code = reponse.json()["detail"]["error"]["code"] if reponse.status_code == 401 else None
    return reponse.status_code, code


REFUS = (401, "INVALID_DEVICE_ID")


async def test_numero_cree_puis_accepte(client):
    """Deux appareils reçoivent deux numéros différents, tous deux acceptés."""
    premier, second = await creer(client), await creer(client)
    assert premier != second
    assert await essayer(client, premier) == (405, None)
    assert await essayer(client, second) == (405, None)


async def test_numero_ni_garde_en_cache_ni_bavard(client):
    """La réponse ne contient que le numéro, et aucun intermédiaire ne doit la resservir à un autre."""
    reponse = await client.post("/appareils")
    assert list(reponse.json()) == ["device_id"]
    assert reponse.headers["cache-control"] == "no-store"
    alea = reponse.json()["device_id"].split(".")[1]
    assert len(base64.urlsafe_b64decode(alea + "==")) == 16


async def test_sans_numero_rien_ne_change(client):
    """L'en-tête reste facultatif."""
    assert (await client.get("/face/tokenize")).status_code == 405


async def test_chaque_caractere_compte(client):
    """Changer un seul caractère, où que ce soit, rend le numéro faux."""
    from services.appareil import numero_valide

    numero = await creer(client)
    assert numero_valide(numero)
    for place, lettre in enumerate(numero):
        for autre in "AB_":
            if autre != lettre:
                assert not numero_valide(numero[:place] + autre + numero[place + 1 :])


@pytest.mark.parametrize(
    "abimer",
    [
        lambda n: "",
        lambda n: n[:-1],
        lambda n: n + "A",
        lambda n: n + " x",
        lambda n: n.upper(),
        lambda n: n.rsplit(".", 1)[0],
        lambda n: n.rsplit(".", 1)[0] + ".",
        lambda n: "a1." + "A" * 22 + "." + "A" * 43,
        lambda n: "' OR 1=1 --",
        lambda n: "é" * 69,
        lambda n: "A" * 50_000,
    ],
    ids=["vide", "tronque", "allonge", "suite", "majuscules", "sans-signature", "signature-vide", "invente", "sql",
         "accents", "enorme"],
)
async def test_numero_faux_refuse(client, abimer):
    """Un numéro abîmé ou inventé reçoit 401."""
    numero = abimer(await creer(client)).encode()
    assert await essayer(client, numero) == REFUS


async def test_signature_d_un_autre_appareil_refusee(client):
    """Échanger les signatures de deux vrais numéros ne donne pas un vrai numéro."""
    premier, second = await creer(client), await creer(client)
    assert await essayer(client, premier.rsplit(".", 1)[0] + "." + second.rsplit(".", 1)[1]) == REFUS


async def test_deux_numeros_dans_la_meme_demande(client):
    """Deux en-têtes laisseraient un doute sur l'appareil : refus."""
    numero = await creer(client)
    reponse = await client.get("/face/tokenize", headers=[(ENTETE, numero), (ENTETE, numero)])
    assert reponse.status_code == 401


async def test_refus_avant_de_lire_le_contenu(client):
    """Un numéro faux est refusé sans lire un seul octet du fichier."""
    lus = []

    from app import app

    messages = []

    async def recevoir():
        """Fournit un contenu court, et note que l'API l'a demandé."""
        lus.append(1)
        return {"type": "http.request", "body": b"x", "more_body": False}

    async def envoyer(message):
        """Garde la réponse."""
        messages.append(message)

    portee = {
        "type": "http", "method": "POST", "path": "/face/tokenize", "raw_path": b"/face/tokenize", "query_string": b"",
        "headers": [(b"x-device-id", b"faux"), (b"content-type", b"multipart/form-data; boundary=x")],
        "client": ("10.0.0.1", 1), "server": ("t", 80), "scheme": "http", "http_version": "1.1", "root_path": "",
    }
    await app(portee, recevoir, envoyer)
    assert messages[0]["status"] == 401
    assert lus == []


@pytest.mark.parametrize(("methode", "chemin", "statut"), [("POST", "/appareils", 201), ("GET", "/health", 200)])
async def test_numero_faux_ne_bloque_pas_le_renouvellement(client, methode, chemin, statut):
    """Une application au numéro périmé doit pouvoir en demander un autre, même en l'envoyant encore."""
    assert (await client.request(methode, chemin, headers={ENTETE: "perime"})).status_code == statut


def test_numero_valable_apres_redemarrage():
    """Un autre processus, avec les mêmes secrets, reconnaît le numéro ; avec d'autres secrets, non."""
    from services.appareil import creer_numero

    programme = "import sys; from services.appareil import numero_valide; print(numero_valide(sys.argv[1]))"

    def verifier(secret):
        """Vérifie le numéro dans un nouveau processus."""
        environnement = {**os.environ, **({"VISION_SECRET_PART1": secret} if secret else {})}
        commande = [sys.executable, "-c", programme, creer_numero()]
        return subprocess.run(commande, env=environnement, capture_output=True, text=True, check=True).stdout.strip()

    assert verifier(None) == "True"
    assert verifier("un-autre-secret-de-plus-de-32-caracteres") == "False"


@given(st.text(max_size=100))
def test_aucun_texte_quelconque_accepte(texte):
    """Aucun texte fabriqué ne passe, et aucun ne provoque d'erreur."""
    from services.appareil import numero_valide

    assert not numero_valide(texte)


async def test_appareil_suivi_dans_les_journaux(client, lignes):
    """Les appels d'un appareil se retrouvent ensemble, sans que le journal permette de se faire passer pour lui."""
    premier, second = await creer(client), await creer(client)
    for numero in (premier, second, premier):
        await essayer(client, numero)
    await client.get("/face/tokenize")
    await essayer(client, "faux")
    creations, appels = lignes[:2], lignes[2:]
    courts = [ligne["appareil"] for ligne in appels]
    assert courts[0] == courts[2] != courts[1]
    assert courts[3:] == [None, None]
    assert appels[4]["code"] == "INVALID_DEVICE_ID"
    # La création porte déjà la forme courte : le parcours commence au premier lancement
    assert [ligne["appareil"] for ligne in creations] == courts[:2]
    texte = json.dumps(lignes)
    assert not any(morceau in texte for numero in (premier, second) for morceau in numero.split(".")[1:])
    assert await essayer(client, courts[0]) == REFUS
