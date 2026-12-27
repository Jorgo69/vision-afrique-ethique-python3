"""
Fichiers piégés envoyés à l'API (E-011, E-012, E-014).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 21:36
@ Description: Images géantes, faux types, passes répétées et envois énormes

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 08:57
"""
import socket
import threading
import time
from collections.abc import Iterator

import cv2
import numpy as np
import pytest
import uvicorn

from core.errors import ErrorCode
from services.controle_image import ImageRefusee
from tests import pieges

MO = 1024 * 1024


@pytest.fixture
def analyses(client, monkeypatch):
    """Remplace l'analyse et note chaque image qui l'atteint."""
    recues: list[bytes] = []

    def sans_visage(contenu):
        """Note l'image, puis répond qu'aucun visage n'est visible."""
        recues.append(contenu)
        raise ImageRefusee(ErrorCode.NO_FACE_DETECTED)

    monkeypatch.setattr("api.endpoints.face.empreinte_du_visage", sans_visage)
    return recues


async def envoyer(client, contenu, nom="a.jpg", type_mime="image/jpeg"):
    """Envoie un fichier et renvoie le statut et le code d'erreur."""
    reponse = await client.post("/face/tokenize", files={"image": (nom, contenu, type_mime)})
    return reponse.status_code, reponse.json()["detail"]["error"]["code"]


@pytest.mark.parametrize(
    ("fabrique", "attendu"),
    [
        (lambda: pieges.png(20_000, 20_000), "IMAGE_DIMENSIONS_TOO_LARGE"),
        (lambda: pieges.png(10_000, 5_001), "IMAGE_DIMENSIONS_TOO_LARGE"),
        (lambda: pieges.jpeg_a_passes(500), "IMAGE_CORRUPTED"),
        # Une fausse fin d'image cachée dans un commentaire ne doit pas arrêter le comptage
        (lambda: pieges.avec_commentaire(pieges.jpeg_a_passes(500), b"\xff\xd9"), "IMAGE_CORRUPTED"),
        (lambda: pieges.png_en_miettes(5_000), "IMAGE_CORRUPTED"),
        (lambda: pieges.jpeg_en_miettes(5_000), "IMAGE_CORRUPTED"),
        (lambda: pieges.image("GIF"), "INVALID_IMAGE_FORMAT"),
        (lambda: pieges.image("BMP"), "INVALID_IMAGE_FORMAT"),
        (lambda: pieges.image("TIFF"), "INVALID_IMAGE_FORMAT"),
        (lambda: b"\0\0\0\x18ftypheic" + b"\0" * 100, "INVALID_IMAGE_FORMAT"),
        (lambda: pieges.image("PPM"), "IMAGE_CORRUPTED"),
        (lambda: b"<svg onload='alert(1)'/>", "IMAGE_CORRUPTED"),
    ],
    ids=[
        "geante", "juste-trop-grande", "passes", "passes-fausse-fin", "png-miettes", "jpeg-miettes",
        "gif", "bmp", "tiff", "heic", "ppm", "svg",
    ],
)
async def test_piege_refuse_sans_ouvrir(client, analyses, fabrique, attendu):
    """Un fichier piégé annoncé comme JPEG est refusé avant tout décodage."""
    assert await envoyer(client, fabrique()) == (400, attendu)
    assert analyses == []


@pytest.mark.parametrize(
    ("contenu", "nom", "type_mime"),
    [
        (pieges.image("PNG"), "a.jpg", "image/jpeg"),
        (pieges.image("WEBP"), "a", "application/octet-stream"),
        (pieges.jpeg(), "a.txt", "text/plain"),
        (pieges.jpeg(progressive=True), "a.jpg", "image/jpeg"),
        # Les photos animées de téléphone ont une vidéo collée à la fin, où tout peut apparaître
        (pieges.jpeg() + b"\0\0" + b"\xff\xda\0\2" * 500, "a.jpg", "image/jpeg"),
        (pieges.avec_commentaire(pieges.jpeg(), b"\xff\xda\0\2" * 500), "a.jpg", "image/jpeg"),
    ],
    ids=["png-nomme-jpg", "webp-sans-type", "jpeg-nomme-txt", "progressif-normal", "photo-animee", "miniature"],
)
async def test_vraie_image_acceptee_malgre_son_nom(client, analyses, contenu, nom, type_mime):
    """Seul le contenu compte : une vraie image atteint l'analyse, inchangée."""
    assert await envoyer(client, contenu, nom, type_mime) == (400, "NO_FACE_DETECTED")
    assert analyses == [contenu]


async def test_image_geante_au_type_inconnu_garde_la_vraie_raison(client, analyses):
    """Le type annoncé ne remplace pas une raison plus précise."""
    refus = await envoyer(client, pieges.png(10_000, 5_001), "a.txt", "text/plain")
    assert refus == (400, "IMAGE_DIMENSIONS_TOO_LARGE")


async def test_photo_de_50_megapixels_acceptee(client, analyses):
    """La limite annoncée est incluse."""
    assert (await envoyer(client, pieges.png(10_000, 5_000)))[1] == "NO_FACE_DETECTED"


def test_deux_entetes_refuses_par_le_decodeur():
    """Un PNG qui montre de petites dimensions au contrôle n'est pas ouvert en grand ensuite."""
    assert cv2.imdecode(np.frombuffer(pieges.png_deux_entetes(), np.uint8), cv2.IMREAD_COLOR) is None


# ============================================
# Envois énormes, sur un vrai serveur
# ============================================

@pytest.fixture(scope="module")
def port() -> Iterator[int]:
    """Lance l'API réelle sur un port libre, sans charger le modèle."""
    from app import app

    serveur = uvicorn.Server(uvicorn.Config(app, port=0, log_level="error", lifespan="off"))
    fil = threading.Thread(target=serveur.run)
    fil.start()
    fin = time.monotonic() + 20
    while not serveur.started and time.monotonic() < fin:
        time.sleep(0.02)
    yield serveur.servers[0].sockets[0].getsockname()[1]
    serveur.should_exit = True
    fil.join(20)


def pousser(port: int, entete: str, morceau: bytes, total: int, premier: bytes = b"") -> tuple[int, bytes]:
    """
    Envoie jusqu'à `total` octets et s'arrête dès que le serveur répond ou coupe.

    @returns le nombre d'octets partis et le début de la réponse
    """
    debut = (
        "POST /face/tokenize HTTP/1.1\r\nHost: test\r\n"
        f"Content-Type: multipart/form-data; boundary=x\r\n{entete}\r\n\r\n"
    )
    partis, reponse = 0, b""
    with socket.create_connection(("127.0.0.1", port), timeout=20) as prise:
        prise.sendall(debut.encode() + premier)
        try:
            while partis < total:
                prise.sendall(morceau)
                partis += len(morceau)
                # Regarder si une réponse est déjà arrivée, sans l'attendre
                prise.settimeout(0.001)
                try:
                    reponse = prise.recv(4096)
                    break
                except TimeoutError:
                    prise.settimeout(20)
            reponse = reponse or prise.recv(4096)
        except (ConnectionResetError, BrokenPipeError):
            # Le serveur a coupé pendant l'envoi : c'est le but recherché
            pass
    return partis, reponse


def test_envoi_enorme_annonce_refuse_aussitot(port):
    """200 Mo annoncés : refus avant qu'un seul octet du contenu soit envoyé."""
    _, reponse = pousser(port, f"Content-Length: {200 * MO}", b"", 0)
    assert reponse.startswith(b"HTTP/1.1 400") and b"IMAGE_TOO_LARGE" in reponse


def test_envoi_enorme_sans_annonce_coupe_en_route(port):
    """Sans taille annoncée, l'envoi est coupé vers 11 Mo au lieu d'être reçu en entier."""
    partie = b"--x\r\nContent-Disposition: form-data; name=\"image\"; filename=\"a.jpg\"\r\n\r\n"
    # Le premier morceau ouvre le fichier du formulaire, les suivants le remplissent
    premier = f"{len(partie):x}\r\n".encode() + partie + b"\r\n"
    morceau = b"10000\r\n" + b"a" * 65536 + b"\r\n"
    partis, reponse = pousser(port, "Transfer-Encoding: chunked", morceau, 200 * MO, premier)
    # Le système garde quelques Mo en transit entre les deux programmes
    assert partis < 30 * MO
    assert reponse == b"" or b"IMAGE_TOO_LARGE" in reponse


async def test_taille_annoncee_mensongere(client):
    """Une petite taille annoncée ne permet pas d'envoyer plus : les octets sont comptés."""

    async def contenu():
        """Produit 12 Mo par morceaux."""
        yield b"--x\r\nContent-Disposition: form-data; name=\"image\"; filename=\"a.jpg\"\r\n\r\n"
        for _ in range(12):
            yield b"a" * MO

    reponse = await client.post(
        "/face/tokenize",
        content=contenu(),
        headers={"content-type": "multipart/form-data; boundary=x", "content-length": "10"},
    )
    assert (reponse.status_code, reponse.json()["detail"]["error"]["code"]) == (400, "IMAGE_TOO_LARGE")
