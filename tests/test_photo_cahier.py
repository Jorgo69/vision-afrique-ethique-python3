"""
Photo d'une page de cahier, de l'envoi à la validation (T-04, F-01).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:53
@ Description: Faux moteur pour les règles, vrai moteur pour la lecture

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 15:03
"""
import asyncio
import io
import sqlite3
from collections.abc import Callable
from itertools import count
from pathlib import Path

import numpy as np
import pytest
from httpx import AsyncClient, Response
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from cahier.lecture.lignes import Morceau
from tests.outils_cahier import AUJOURD_HUI, Cahier, erreur

JOUR = "/".join(reversed(AUJOURD_HUI.split("-")))
TEXTE = [JOUR, "Awa 3 savon 45 000 reste 15 000", "Koffi 2 huile 6 000 reste 0", "Awa a payé 5 000", "Total 51 000"]
_numeros = count()
type Lire = Callable[..., list[int]]


def photo(couleur: int = 200, format_: str = "PNG") -> bytes:
    """@returns une petite image unie"""
    sortie = io.BytesIO()
    Image.new("RGB", (60, 80), (couleur,) * 3).save(sortie, format_)
    return sortie.getvalue()


async def envoyer(cahier: Cahier, contenu: bytes, cle: str | None = None) -> Response:
    """Envoie une photo, avec une Idempotency-Key neuve sauf si elle est donnée."""
    entetes = {"Authorization": f"Bearer {cahier.cle}", "Idempotency-Key": cle or f"photo-{next(_numeros):06d}"}
    return await cahier.client.post(f"/cahiers/{cahier.id}/photos", files={"image": ("p.jpg", contenu, "image/jpeg")}, headers=entetes)


@pytest.fixture
def moteur(monkeypatch: pytest.MonkeyPatch, client: AsyncClient) -> Lire:
    """@returns de quoi choisir le texte que le moteur va lire. Donne la liste, remplie, des tailles d'images lues"""

    def choisir(*lignes: str) -> list[int]:
        """Installe un faux moteur."""
        lues: list[int] = []

        class Faux:
            """Lit toujours la même chose."""

            def lire(self, image: np.ndarray) -> list[Morceau]:
                """Compte les lectures."""
                lues.append(max(image.shape))
                return [Morceau(texte, 0, 50 * rang, 30) for rang, texte in enumerate(lignes)]

        monkeypatch.setattr("cahier.lecture.photo.obtenir_moteur", Faux)
        return lues

    return choisir


async def test_de_la_photo_aux_comptes(cahier: Cahier, moteur: Lire) -> None:
    """La page est proposée, complétée par le commerçant, puis validée en acceptant chaque somme lue."""
    moteur(*TEXTE)
    page = (await envoyer(cahier, photo())).json()
    assert (page["version"], page["lu"], page["total"], page["somme"]) == (1, TEXTE, 51000, 51000)
    assert [x["ligne"]["date"] for x in page["lignes"]] == [AUJOURD_HUI] * 3
    assert "ecritures" in (await cahier.lire("/ecritures")).json()
    assert (await cahier.lire("/ecritures")).json()["ecritures"] == []
    # « payé » n'est pas écrit : proposé, jamais rempli tout seul
    assert {"champ": "paye", "valeur": 30000} in page["lignes"][0]["suggestions"]
    assert erreur(await cahier.valider(page)) == (422, "VALIDATION_REFUSED")

    lignes = [x["ligne"] for x in page["lignes"]]
    lignes[0]["paye"], lignes[1]["paye"] = 30000, 6000
    page = (await cahier.agir("PUT", f"/pages/{page['id']}", {"version": 1, "lignes": lignes, "total": 51000})).json()
    assert page["lu"] == TEXTE
    assert {c["raison"] for x in page["lignes"] for c in x["constats"]} == {"lecture_a_confirmer"}
    assert erreur(await cahier.valider(page, accepter=False)) == (422, "VALIDATION_REFUSED")
    assert (await cahier.valider(page)).status_code == 201
    assert (await cahier.lire("/dettes")).json()["total"] == 10000


async def test_photo_jamais_gardee(cahier: Cahier, moteur: Lire, base_cahier: Path) -> None:
    """Ni la photo pendant l'attente, ni le texte lu après la validation."""
    moteur("Awa Unique a payé 5 000")
    contenu = photo(77)
    page = (await envoyer(cahier, contenu)).json()
    fichiers = b"".join(f.read_bytes() for f in base_cahier.parent.iterdir())
    assert contenu[8:60] not in fichiers and b"IHDR" not in fichiers
    page["lignes"][0]["ligne"]["date"] = AUJOURD_HUI
    page = (await cahier.agir("PUT", f"/pages/{page['id']}", {"version": 1, "lignes": [page["lignes"][0]["ligne"]]})).json()
    assert (await cahier.valider(page)).status_code == 201
    with sqlite3.connect(base_cahier) as connexion:
        assert connexion.execute("SELECT contenu, lu FROM pages").fetchall() == [(None, None)]


async def test_meme_photo_refusee(cahier: Cahier, client: AsyncClient, moteur: Lire) -> None:
    """Le même fichier donne 409 et sa page, sans relire. Page jetée ou autre cahier : accepté."""
    lues = moteur(*TEXTE)
    page = (await envoyer(cahier, photo())).json()
    refus = await envoyer(cahier, photo())
    assert erreur(refus) == (409, "PHOTO_ALREADY_SENT")
    assert refus.json()["detail"]["error"]["page"] == page["id"]
    assert len(lues) == 1
    cree = (await client.post("/cahiers")).json()
    assert (await envoyer(Cahier(client, cree["id"], cree["cle"]), photo())).status_code == 201
    await cahier.agir("DELETE", f"/pages/{page['id']}")
    assert (await envoyer(cahier, photo())).status_code == 201


async def test_renvoi_apres_une_coupure(cahier: Cahier, moteur: Lire) -> None:
    """Même clé : même réponse, sans relire. Même clé, autre photo : refus. Photos simultanées : une seule page."""
    lues = moteur(*TEXTE)
    premiere, seconde = [await envoyer(cahier, photo(), cle="coupure-01") for _ in range(2)]
    assert (seconde.status_code, seconde.json()) == (201, premiere.json())
    assert seconde.headers["idempotent-replayed"] == "true"
    assert len(lues) == 1
    assert erreur(await envoyer(cahier, photo(1), cle="coupure-01")) == (422, "IDEMPOTENCY_KEY_REUSED")
    statuts = [r.status_code for r in await asyncio.gather(*(envoyer(cahier, photo(2)) for _ in range(3)))]
    assert sorted(statuts) == [201, 409, 409]
    assert len((await cahier.lire("/pages")).json()["pages"]) == 2


@pytest.mark.parametrize(
    "lignes",
    [
        ["Les animaux de la ferme", "sont le mouton et la poule", "Ils mangent du mais"],
        # Une page d'histoire a des dates, mais pas à chaque ligne
        ["Il découvre le pays", "en 1492 avec trois", "bateaux puis revient", "raconter son voyage"],
        ["Awa savon"],
    ],
)
async def test_page_sans_ventes_refusee(cahier: Cahier, moteur: Lire, lignes: list[str]) -> None:
    """Une page d'école ne devient pas une liste de ventes vides, et ne bloque pas la photo suivante."""
    moteur(*lignes)
    assert erreur(await envoyer(cahier, photo())) == (400, "NOT_A_SALES_PAGE")
    assert (await cahier.lire("/pages")).json() == {"pages": []}
    moteur(*TEXTE)
    assert (await envoyer(cahier, photo())).status_code == 201


@pytest.mark.parametrize(
    "lignes",
    [
        # Mal lue, mais une ligne sur trois garde un nombre : mieux vaut la proposer que la perdre
        ["Awa savon", "Koffi huile", "Awa 3 savon 4z 000"],
        ["Ventes du marché", "Merci", "Total 51 000"],
    ],
)
async def test_page_de_ventes_mal_lue_gardee(cahier: Cahier, moteur: Lire, lignes: list[str]) -> None:
    """Le refus ne doit jamais faire perdre une vraie page."""
    moteur(*lignes)
    assert (await envoyer(cahier, photo())).status_code == 201


async def test_photos_refusees(cahier: Cahier, client: AsyncClient, moteur: Lire) -> None:
    """Rien à lire, trop de lignes, faux fichier, mauvaise clé : un code clair, et aucune page."""
    moteur()
    assert erreur(await envoyer(cahier, photo())) == (400, "NO_TEXT_FOUND")
    lues = moteur(*(f"Awa 1 riz {n}00" for n in range(1, 102)))
    assert erreur(await envoyer(cahier, photo())) == (400, "TOO_MANY_LINES")
    assert erreur(await envoyer(cahier, b"%PDF-1.4")) == (400, "INVALID_IMAGE_FORMAT")
    assert erreur(await envoyer(cahier, photo()[:60])) == (400, "IMAGE_CORRUPTED")
    assert erreur(await envoyer(Cahier(client, cahier.id, "x" * 43), photo())) == (404, "NOTEBOOK_NOT_FOUND")
    assert len(lues) == 1
    assert (await cahier.lire("/pages")).json() == {"pages": []}
    # La même photo peut être renvoyée : elle n'a rien créé
    moteur(*TEXTE)
    assert (await envoyer(cahier, photo())).status_code == 201


async def test_taille_acceptee(cahier: Cahier, client: AsyncClient, moteur: Lire) -> None:
    """Une photo dépasse la limite des textes, qui reste en place pour les autres routes du cahier."""
    lues = moteur(*TEXTE)
    bruit = io.BytesIO()
    Image.fromarray(np.random.default_rng(1).integers(0, 255, (3000, 400, 3), np.uint8)).save(bruit, "PNG")
    assert len(bruit.getvalue()) > 3_000_000
    assert (await envoyer(cahier, bruit.getvalue())).status_code == 201
    # Réduite avant la lecture
    assert lues == [2000]
    entetes = {"Authorization": f"Bearer {cahier.cle}", "Idempotency-Key": "trop-gros-1"}
    gros = await client.post(f"/cahiers/{cahier.id}/pages", content=b"x" * 300_000, headers=entetes)
    assert erreur(gros) == (413, "REQUEST_TOO_LARGE")
    assert erreur(await envoyer(cahier, b"x" * 12_000_000)) == (400, "IMAGE_TOO_LARGE")


async def test_l_api_repond_pendant_une_lecture(cahier: Cahier, client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """Une lecture longue ne bloque pas les autres (E-005)."""
    import threading

    debut, suite = threading.Event(), threading.Event()

    class Lent:
        """Attend qu'on lui dise de finir."""

        def lire(self, image: np.ndarray) -> list[Morceau]:
            """Bloque son fil, 5 s au plus."""
            debut.set()
            assert suite.wait(5)
            return [Morceau("Awa 1 riz 500", 0, 0, 30)]

    monkeypatch.setattr("cahier.lecture.photo.obtenir_moteur", Lent)
    envoi = asyncio.create_task(envoyer(cahier, photo()))
    assert await asyncio.to_thread(debut.wait, 5)
    assert (await client.get("/health")).status_code == 200
    assert (await cahier.lire("/pages")).json() == {"pages": []}
    suite.set()
    assert (await envoi).status_code == 201


async def test_rien_dans_les_journaux(cahier: Cahier, moteur: Lire, lignes: list[str]) -> None:
    """Ni nom, ni somme lus."""
    moteur("Awa Secrete 3 savon 45 678")
    assert (await envoyer(cahier, photo())).status_code == 201
    assert lignes and not any(secret in ligne for ligne in lignes for secret in ("Secrete", "45 678", "45678"))


# --- Vrai moteur ---


def page_dessinee() -> Image.Image:
    """@returns une page écrite avec la police fournie par Pillow. Prouve que la chaîne marche, pas qu'elle lit une main"""
    image = Image.new("RGB", (1000, 700), (244, 240, 228))
    dessin, police = ImageDraw.Draw(image), ImageFont.load_default(44)
    for rang, ligne in enumerate(TEXTE):
        dessin.text((60, 60 + 110 * rang), ligne, font=police, fill=(30, 40, 110))
    return image


@pytest.mark.modele
@pytest.mark.parametrize("quarts", range(4), ids=["droite", "gauche", "envers", "droite-couchee"])
async def test_vraie_lecture(cahier: Cahier, quarts: int) -> None:
    """La page est lue pareil dans les quatre sens."""
    sortie = io.BytesIO()
    page_dessinee().rotate(90 * quarts, expand=True).save(sortie, "JPEG", quality=85)
    page = (await envoyer(cahier, sortie.getvalue())).json()
    assert [(x["ligne"]["client"], x["ligne"].get("total", x["ligne"].get("montant"))) for x in page["lignes"]] == [
        ("Awa", 45000), ("Koffi", 6000), ("Awa", 5000),
    ]
    assert (page["total"], page["lignes"][0]["ligne"]["date"], page["conseils"]) == (51000, AUJOURD_HUI, [])


@pytest.mark.modele
async def test_flou_signale_et_mur_blanc(cahier: Cahier) -> None:
    """Un flou fort est dit au commerçant. Une photo sans texte est refusée."""
    from cahier.lecture.photo import NETTETE_MIN, nettete

    def mesure(flou: float) -> float:
        """@returns la netteté de la page, floutée"""
        return nettete(np.asarray(page_dessinee().filter(ImageFilter.GaussianBlur(flou))))

    assert mesure(0) > mesure(2) > NETTETE_MIN > mesure(5)
    sortie = io.BytesIO()
    page_dessinee().filter(ImageFilter.GaussianBlur(5)).save(sortie, "PNG")
    reponse = await envoyer(cahier, sortie.getvalue())
    assert reponse.status_code == 400 or reponse.json()["conseils"] == ["photo_floue"]
    assert erreur(await envoyer(cahier, photo())) == (400, "NO_TEXT_FOUND")
