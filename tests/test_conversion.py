"""
PDF, HEIC et autres formats d'une pièce d'identité (D-067).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 17:32
@ Description: Chaque format, puis fichiers piégés, avec des pièces inventées
"""
import datetime as dt
import io
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import pytest
from httpx import AsyncClient
from PIL import Image

from core.errors import ErrorCode
from identite.decision import Visage
from identite.lecture import lire_piece
from identite.mrz import lire_mrz
from services import conversion
from services.controle_image import ImageRefusee
from services.conversion import en_images
from services.portrait import trouver_portrait
from services.qualite_visage import portrait_principal
from tests.identite.test_mrz import CARTE
from tests.test_identite import PIECES, controler
from tests.test_preuve_de_vie import ModeleDeTetes, erreur, modele, photo

__all__ = ["modele"]


def fichier(format_: str, *images: Image.Image, **options: object) -> bytes:
    """@returns les images dans un seul fichier, une par page"""
    sortie = io.BytesIO()
    premiere, *autres = images or (Image.new("RGB", (400, 300), (10, 120, 200)),)
    if autres:
        options |= {"save_all": True, "append_images": autres}
    premiere.save(sortie, format_, **options)
    return sortie.getvalue()


def taille(image: bytes) -> tuple[int, int]:
    """@returns largeur et hauteur, seulement si c'est un JPEG"""
    with Image.open(io.BytesIO(image), formats=("JPEG",)) as ouverte:
        return ouverte.size


@pytest.mark.parametrize("format_", ["AVIF", "TIFF", "BMP"])
def test_formats_convertis(format_: str) -> None:
    """Mêmes dimensions, mêmes couleurs."""
    (image,) = en_images(fichier(format_))
    assert taille(image) == (400, 300)
    pixel = np.asarray(Image.open(io.BytesIO(image)))[150, 200].astype(int)
    assert np.abs(pixel - (10, 120, 200)).max() < 6


@pytest.mark.parametrize("format_", ["JPEG", "PNG", "WEBP"])
def test_formats_directs_inchanges(format_: str) -> None:
    """Aucun programme lancé pour ce que l'API lit déjà."""
    contenu = fichier(format_)
    assert en_images(contenu) == [contenu]


def test_pdf() -> None:
    """Une image par page, assez grande pour lire une carte posée sur une feuille."""
    feuille = Image.new("RGB", (1240, 1754), "white")
    assert [max(taille(i)) for i in en_images(fichier("PDF", feuille, feuille, resolution=150))] == [3509, 3509]


def test_photo_d_iphone() -> None:
    """Vraie image HEIC d'une carte inventée."""
    (image,) = en_images((PIECES / "piece_carte.heic").read_bytes())
    assert taille(image) == Image.open(PIECES / "piece_carte.jpg").size


@pytest.mark.parametrize(
    ("contenu", "code"),
    [
        (b"%PDF-1.4", ErrorCode.PDF_REFUSED),
        (b"%PDF-1.7\n" + bytes(range(256)) * 50, ErrorCode.PDF_REFUSED),
        (fichier("PDF", *[Image.new("RGB", (50, 50))] * 3), ErrorCode.PDF_REFUSED),
        # Bien plus petit que ce qu'il demande d'ouvrir : 100 mégapixels
        (fichier("TIFF", Image.new("1", (10_000, 10_000)), compression="group4"), ErrorCode.IMAGE_DIMENSIONS_TOO_LARGE),
        (fichier("TIFF", Image.new("1", (30_000, 30_000)), compression="group4"), ErrorCode.IMAGE_DIMENSIONS_TOO_LARGE),
        (fichier("TIFF")[:200], ErrorCode.IMAGE_CORRUPTED),
        (b"\0\0\0\x18ftypheic" + b"\0" * 100, ErrorCode.IMAGE_CORRUPTED),
        # Vidéo, GIF, texte
        (b"\0\0\0\x18ftypmp42" + b"\0" * 100, ErrorCode.INVALID_IMAGE_FORMAT),
        (fichier("GIF"), ErrorCode.INVALID_IMAGE_FORMAT),
        (b"bonjour", ErrorCode.IMAGE_CORRUPTED),
        (b"", ErrorCode.IMAGE_CORRUPTED),
    ],
)
def test_fichiers_refuses(contenu: bytes, code: ErrorCode) -> None:
    """Un code clair, jamais une panne."""
    with pytest.raises(ImageRefusee) as refus:
        en_images(contenu)
    assert refus.value.code is code


def test_page_geante() -> None:
    """Un PDF peut annoncer une page de plusieurs kilomètres : elle est dessinée à la taille habituelle."""
    contenu = fichier("PDF", Image.new("RGB", (100, 100)), resolution=0.5)
    assert max(taille(en_images(contenu)[0])) == 3509


def test_programme_sans_secret_et_arrete(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Le lecteur de fichiers ne reçoit aucune clé, et un fichier sans fin est abandonné."""
    espion = tmp_path / "espion.py"
    espion.write_text("import os, sys; sys.exit(3 if any('VIS' in k for k in os.environ) else 4)")
    monkeypatch.setattr(conversion, "_PROGRAMME", espion)
    with pytest.raises(ImageRefusee) as refus:
        en_images(b"%PDF-")
    assert refus.value.code is ErrorCode.IMAGE_DIMENSIONS_TOO_LARGE
    espion.write_text("while True: pass")
    monkeypatch.setattr(conversion, "ATTENTE_MAX", 1)
    debut = time.monotonic()
    with pytest.raises(ImageRefusee):
        en_images(b"%PDF-")
    assert time.monotonic() - debut < 5


def test_memoire_limitee() -> None:
    """La limite est bien posée par le programme, avant d'ouvrir le fichier."""
    code = (
        f"import sys, io, runpy; sys.stdin = io.TextIOWrapper(io.BytesIO(b'x'))\n"
        f"try: runpy.run_path({str(conversion._PROGRAMME)!r}, run_name='__main__')\n"
        f"except SystemExit: pass\n"
        f"try: bytearray(3 * 1024**3)\n"
        f"except MemoryError: print('limitee')"
    )
    assert subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False).stdout == "limitee\n"


async def test_pdf_recto_verso(client: AsyncClient, modele: ModeleDeTetes, monkeypatch: pytest.MonkeyPatch) -> None:
    """Un seul PDF pour les deux faces, portrait sur l'une ou l'autre page. Un mauvais PDF n'use pas le défi."""
    dos, face = photo(0, 1, visages=0), photo(0, 1)
    pages = [dos, face]
    monkeypatch.setattr("api.endpoints.identite.en_images", lambda contenu: pages if contenu.startswith(b"%PDF") else [contenu])
    monkeypatch.setattr(
        "api.endpoints.identite.lire_piece", lambda contenu, jour: lire_mrz(CARTE, jour) if contenu == dos else None
    )
    assert (await controler(client, b"%PDF-")).json()["raisons"] == ["piece_expiree"]
    pages.reverse()
    assert (await controler(client, b"%PDF-")).json()["raisons"] == ["piece_expiree"]
    monkeypatch.undo()
    assert erreur(await controler(client, b"%PDF-1.4"))[:2] == (400, "PDF_REFUSED")


class Faux:
    """Visage donné par un faux détecteur : largeur, place et certitude."""

    def __init__(self, largeur: float, certitude: float, x: float = 400, y: float = 400) -> None:
        """Place un visage carré."""
        self.largeur = largeur
        self.position = np.array([x, y, largeur, largeur, *[0] * 10, certitude], np.float32)


def test_sens_le_plus_sur() -> None:
    """Un visage couché mal vu dans un sens ne cache pas le bon sens. Puis un second regard, sans la copie pâle."""
    image, vues = np.zeros((1000, 800, 3), np.uint8), []
    reponses = iter([[Faux(100, 0.75)], [], [Faux(100, 0.95), Faux(40, 0.9)], [], [Faux(40, 0.99), Faux(104, 0.97)]])

    def detecter(vue: np.ndarray) -> list[Faux]:
        """Note la taille de l'image regardée."""
        vues.append(vue.shape[:2])
        return next(reponses)

    cadre, visage = trouver_portrait(image, detecter, portrait_principal)
    assert vues == [(1000, 800), (800, 1000), (800, 1000), (1000, 800), (250, 250)]
    assert (cadre.shape[:2], visage.largeur) == ((250, 250), 104)


def test_portrait_au_bord_et_absent() -> None:
    """Second regard sans résultat : le premier est gardé. Aucun visage : refus."""
    image = np.zeros((500, 500, 3), np.uint8)
    reponses = iter([[Faux(100, 0.9, 0, 0)], [], [], [], []])
    vue, visage = trouver_portrait(image, lambda _: next(reponses), portrait_principal)
    assert (vue.shape, visage.largeur) == (image.shape, 100)
    with pytest.raises(ImageRefusee) as refus:
        trouver_portrait(image, lambda _: [], portrait_principal)
    assert refus.value.code is ErrorCode.NO_FACE_DETECTED


@pytest.mark.modele
@pytest.mark.parametrize("sens", [None, cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_90_COUNTERCLOCKWISE, cv2.ROTATE_180])
def test_scan_complet(sample_image_bytes: bytes, sens: int | None) -> None:
    """Feuille scannée en PDF : lignes codées droites, portrait dans un autre sens. Comme un vrai scan de carte."""
    from api.endpoints.identite import _comparer
    from services.face_extractor import empreinte_du_visage

    visage = cv2.imdecode(np.frombuffer(sample_image_bytes, np.uint8), cv2.IMREAD_COLOR)
    visage = cv2.resize(visage, (300, round(300 * visage.shape[0] / visage.shape[1])), interpolation=cv2.INTER_AREA)
    carte = cv2.resize(cv2.imread(str(PIECES / "piece_carte.jpg")), (1016, 690), interpolation=cv2.INTER_AREA)
    feuille = np.full((3508, 2480, 3), 255, np.uint8)
    tourne = visage if sens is None else cv2.rotate(visage, sens)
    feuille[600 : 600 + tourne.shape[0], 700 : 700 + tourne.shape[1]] = tourne
    feuille[1500:2190, 700:1716] = carte
    pages = en_images(fichier("PDF", Image.fromarray(feuille[:, :, ::-1]), resolution=300))
    assert lire_piece(pages[0], dt.date(2027, 1, 1))
    assert _comparer(pages, [empreinte_du_visage(sample_image_bytes)]) is Visage.IDENTIQUE
