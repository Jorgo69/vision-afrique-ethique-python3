"""
Envois massifs (F-08) : débit par adresse et file d'attente limitée.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 22:05
@ Description: 30 demandes par minute et par adresse, 20 analyses en attente

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 23:33

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 08:57
"""
import asyncio
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from httpx import ASGITransport, AsyncClient

ADRESSE = "10.0.0.1"


async def demander(adresse=ADRESSE, nombre=1, chemin="/face/tokenize", **options):
    """Envoie des demandes depuis une adresse et renvoie les réponses. GET suffit : il compte aussi."""
    from app import app

    transport = ASGITransport(app=app, client=(adresse, 1234))
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        return [await client.get(chemin, **options) for _ in range(nombre)]


def code(reponse):
    """Extrait le code d'erreur standard."""
    return reponse.json()["detail"]["error"]["code"]


# ============================================
# Débit par adresse
# ============================================

async def test_31e_demande_refusee(client):
    """Les 30 premières passent, la suivante reçoit 429 et le délai à attendre."""
    reponses = await demander(nombre=31)
    assert [r.status_code for r in reponses] == [405] * 30 + [429]
    assert code(reponses[-1]) == "TOO_MANY_REQUESTS"
    assert 1 <= int(reponses[-1].headers["retry-after"]) <= 60


async def test_autre_adresse_non_touchee(client):
    """Une adresse bloquée ne gêne pas les autres."""
    await demander(nombre=30)
    assert (await demander())[0].status_code == 429
    assert (await demander("10.0.0.2"))[0].status_code == 405


async def test_x_forwarded_for_ignore(client):
    """Inventer une adresse dans un en-tête ne remet pas le compteur à zéro."""
    await demander(nombre=30)
    for entete in ("X-Forwarded-For", "X-Real-IP", "Forwarded"):
        assert (await demander(headers={entete: "for=9.9.9.9"}))[0].status_code == 429


@pytest.mark.parametrize("chemin", ["/", "/health"])
async def test_sante_jamais_limitee(client, chemin):
    """La surveillance continue de répondre, même pour une adresse bloquée."""
    await demander(nombre=30)
    assert {r.status_code for r in await demander(nombre=40, chemin=chemin)} == {200}


async def test_changer_de_route_ne_contourne_rien(client):
    """Toutes les routes partagent le même compteur."""
    for chemin in ("/face/tokenize", "/face/match", "/face/inconnue"):
        await demander(nombre=10, chemin=chemin)
    assert (await demander(chemin="/face/tokenize/"))[0].status_code == 429


@pytest.mark.parametrize(
    ("premiere", "seconde", "meme"),
    [
        ("2001:db8:1:2::1", "2001:db8:1:2:ffff::9", True),
        ("2001:db8:1:2::1", "2001:db8:1:3::1", False),
        ("::ffff:10.0.0.7", "10.0.0.7", True),
        ("::ffff:10.0.0.7", "::ffff:10.0.0.8", False),
        ("nom-inconnu", "autre-nom", False),
    ],
    ids=["ipv6-meme-reseau", "ipv6-autre-reseau", "ipv4-deguisee", "ipv4-deguisees-differentes", "illisible"],
)
def test_adresses_regroupees(premiere, seconde, meme):
    """Un abonné IPv6 possède des milliards d'adresses : elles comptent pour une seule."""
    from services.debit import cle_adresse

    cles = [cle_adresse({"client": (adresse, 1)}) for adresse in (premiere, seconde)]
    assert (cles[0] == cles[1]) is meme


def test_compteur_remis_a_zero_apres_une_minute(monkeypatch):
    """Le délai annoncé suffit : passé ce temps, l'adresse passe de nouveau."""
    from limits import RateLimitItemPerMinute

    from services.debit import Debit

    debit, debut = Debit(RateLimitItemPerMinute(2)), time.time()
    assert debit.attente(ADRESSE) is None and debit.attente(ADRESSE) is None
    delai = debit.attente(ADRESSE)
    assert delai is not None
    # Avancer l'horloge au lieu d'attendre une vraie minute
    monkeypatch.setattr("time.time", lambda: debut + delai + 1)
    assert debit.attente(ADRESSE) is None


def test_vrai_serveur_refuse_avant_de_lire(client):
    """Sur un vrai serveur, un envoi refusé pour débit reçoit sa réponse sans que son contenu soit lu."""
    from app import app

    serveur = uvicorn.Server(uvicorn.Config(app, port=0, log_level="error", lifespan="off", proxy_headers=False))
    fil = threading.Thread(target=serveur.run)
    fil.start()
    try:
        while not serveur.started and fil.is_alive():
            time.sleep(0.02)
        port = serveur.servers[0].sockets[0].getsockname()[1]
        statuts = []
        for numero in range(31):
            with socket.create_connection(("127.0.0.1", port), timeout=10) as prise:
                # Taille annoncée correcte, mais contenu jamais envoyé pour la dernière demande
                verbe = "POST" if numero == 30 else "GET"
                taille = "Content-Length: 5000000\r\n" if numero == 30 else ""
                entete = f"{verbe} /face/tokenize HTTP/1.1\r\nHost: t\r\nX-Forwarded-For: 6.6.6.{numero}\r\n{taille}\r\n"
                prise.sendall(entete.encode())
                statuts.append(prise.recv(200).split()[1])
        assert statuts == [b"405"] * 30 + [b"429"]
    finally:
        serveur.should_exit = True
        fil.join(20)


def test_docker_ne_croit_pas_les_en_tetes_d_adresse():
    """Sans cette option, uvicorn remplace l'adresse d'un appelant local par celle qu'il invente."""
    assert '"--no-proxy-headers"' in Path("Dockerfile").read_text()


# ============================================
# File d'attente
# ============================================

@pytest.fixture
def modele_bloque(client, monkeypatch):
    """Analyse qui attend le signal, ou 10 s pour ne jamais bloquer la suite de tests."""
    liberer = threading.Event()

    class Modele:
        """Reste dans l'analyse jusqu'au signal."""

        def detecter(self, image):
            """Attend, puis ne trouve aucun visage."""
            liberer.wait(10)
            return []

    monkeypatch.setattr("services.face_extractor._get_model", Modele)
    yield liberer
    liberer.set()


async def envoyer(client, contenu, numero=None):
    """Envoie une image à analyser, depuis un appareil donné ou sans numéro."""
    entetes = {"X-Device-ID": numero} if numero else {}
    return await client.post("/face/tokenize", files={"image": ("a.jpg", contenu, "image/jpeg")}, headers=entetes)


async def test_file_pleine_puis_videe(client, modele_bloque, sample_image_bytes):
    """Une analyse en cours et 20 en attente : la suivante est refusée aussitôt, puis tout reprend."""
    from app import app

    # 7 adresses et 3 places chacune : la file entière est pleine sans qu'un appelant dépasse sa part
    async def depuis(adresse):
        """Envoie une image depuis cette adresse."""
        transport = ASGITransport(app=app, client=(adresse, 1234))
        async with AsyncClient(transport=transport, base_url="http://test") as autre:
            return await envoyer(autre, sample_image_bytes)

    acceptees = [asyncio.create_task(depuis(f"10.0.1.{numero % 7}")) for numero in range(21)]
    await asyncio.sleep(0.3)
    assert not any(tache.done() for tache in acceptees)

    refusee = await asyncio.wait_for(envoyer(client, sample_image_bytes), 2)
    assert (refusee.status_code, code(refusee)) == (503, "SERVER_BUSY")
    assert int(refusee.headers["retry-after"]) >= 1
    assert (await client.get("/health")).status_code == 200

    modele_bloque.set()
    assert {code(r) for r in await asyncio.gather(*acceptees)} == {"NO_FACE_DETECTED"}
    assert code(await envoyer(client, sample_image_bytes)) == "NO_FACE_DETECTED"


async def test_place_rendue_apres_une_erreur_ou_un_abandon(client, modele_bloque, sample_image_bytes):
    """Ni une image refusée ni un appelant parti ne gardent leur place."""
    from services import execution

    assert (await envoyer(client, b"pas une image")).status_code == 400
    abandonnees = [asyncio.create_task(envoyer(client, sample_image_bytes)) for _ in range(3)]
    await asyncio.sleep(0.2)
    assert execution.places_prises() == 3
    for tache in abandonnees:
        tache.cancel()
    await asyncio.gather(*abandonnees, return_exceptions=True)
    assert execution.places_prises() == 0


@pytest.mark.parametrize(("nom", "valeur"), [("DEBIT_PAR_MINUTE", "0"), ("ANALYSES_EN_ATTENTE", "-1")])
def test_reglages_invalides_refuses(monkeypatch, nom, valeur):
    """Un réglage qui bloquerait tout est refusé au démarrage."""
    from core.config import ConfigurationRefusee, charger_settings

    monkeypatch.setenv(nom, valeur)
    with pytest.raises(ConfigurationRefusee, match=nom):
        charger_settings(env_file=None)
