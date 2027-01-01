"""
Contrôle d'identité par l'API (T-17).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 16:16
@ Description: Contrat et cas de fraude avec de faux modèles, puis vrais modèles sur des pièces fictives

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 17:32
"""
import datetime as dt
from pathlib import Path

import cv2
import numpy as np
import pytest
from httpx import AsyncClient, Response

from identite.decision import Visage
from identite.lecture import lire_piece
from identite.mrz import Piece, lire_mrz
from tests.identite.test_mrz import CARTE
from tests.test_preuve_de_vie import ANGLES, ModeleDeTetes, demander, direction, erreur, modele, photo

__all__ = ["modele"]
PIECES = Path("tests/fixtures")


@pytest.fixture
def lue(monkeypatch: pytest.MonkeyPatch) -> dict[str, Piece | None]:
    """@returns de quoi choisir ce que la lecture des lignes codées répond"""
    jour = dt.date(2011, 1, 1)
    choix: dict[str, Piece | None] = {"piece": lire_mrz(CARTE, jour)}
    monkeypatch.setattr("api.endpoints.identite.lire_piece", lambda contenu, jour: choix["piece"])
    return choix


async def controler(client: AsyncClient, piece: bytes, personne: int = 1, challenge: str = "", verso: bytes | None = None) -> Response:
    """Fait les mouvements demandés, et envoie tout."""
    defi, ordres = await demander(client)
    fichiers = [("photos", (f"{i}.png", photo(ANGLES[o], personne), "image/png")) for i, o in enumerate(ordres)]
    fichiers.append(("piece", ("p.png", piece, "image/png")))
    if verso:
        fichiers.append(("verso", ("v.png", verso, "image/png")))
    return await client.post("/identite/verifier", files=fichiers, data={"challenge": challenge or defi})


@pytest.mark.parametrize(
    ("portrait", "lisible", "verdict", "raisons"),
    [
        # Pièce d'exemple expirée depuis 2012
        (photo(0, 1), True, "a_verifier", ["piece_expiree"]),
        (photo(0, 2), True, "ne_correspond_pas", ["visage_different", "piece_expiree"]),
        (photo(0, 1, visages=0), True, "a_verifier", ["portrait_illisible", "piece_expiree"]),
        # Deux grands visages : une personne qui tient sa pièce devant elle
        (photo(0, 1, visages=2), True, "a_verifier", ["portrait_illisible", "piece_expiree"]),
        (photo(0, 1), False, "a_verifier", ["lignes_codees_illisibles"]),
    ],
)
async def test_verdicts(
    client: AsyncClient, modele: ModeleDeTetes, lue: dict[str, Piece | None], portrait: bytes, lisible: bool, verdict: str, raisons: list[str]
) -> None:
    """Un doute va à un humain, un autre visage est refusé."""
    if not lisible:
        lue["piece"] = None
    reponse = await controler(client, portrait)
    assert reponse.status_code == 200, reponse.text
    corps = reponse.json()
    assert (corps["verdict"], corps["raisons"], corps["piece"] is not None) == (verdict, raisons, lisible)
    assert reponse.headers["cache-control"] == "no-store"


async def test_tout_est_juste(client: AsyncClient, modele: ModeleDeTetes, lue: dict[str, Piece | None], lignes: list[str]) -> None:
    """Verdict positif, champs rendus, et rien de personnel dans les journaux."""
    assert lue["piece"]
    lue["piece"] = lire_mrz([CARTE[0], "7408122F3504152UTO<<<<<<<<<<<2", CARTE[2]], dt.date(2027, 1, 1))
    reponse = await controler(client, photo(0, 1))
    assert reponse.json() == {
        "verdict": "correspond",
        "raisons": [],
        "piece": {
            "format": "TD1", "emetteur": "UTO", "numero": "D23145890", "nom": "ERIKSSON", "prenoms": "ANNA MARIA",
            "nationalite": "UTO", "naissance": "1974-08-12", "sexe": "F", "expiration": "2035-04-15",
            "nom_coupe": False,
        },
    }  # fmt: skip
    journal = "".join(lignes)
    assert journal and not any(secret in journal for secret in ("ERIKSSON", "D23145890", "1974"))


async def test_verso(client: AsyncClient, modele: ModeleDeTetes, lue: dict[str, Piece | None], monkeypatch: pytest.MonkeyPatch) -> None:
    """Carte : le portrait vient de la face, les lignes codées de l'autre côté."""
    dos = photo(0, 2)
    monkeypatch.setattr("api.endpoints.identite.lire_piece", lambda contenu, jour: lue["piece"] if contenu == dos else None)
    assert (await controler(client, photo(0, 1), verso=dos)).json()["raisons"] == ["piece_expiree"]
    assert (await controler(client, photo(0, 1))).json()["raisons"] == ["lignes_codees_illisibles"]


async def test_visage_melange_va_a_un_humain(
    client: AsyncClient, modele: ModeleDeTetes, lue: dict[str, Piece | None], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Portrait fabriqué avec deux visages : il ressemble de face, pas sur toutes les photos."""
    vrai = ModeleDeTetes.empreinte
    melange = (direction(1) + 2 * direction(2)) / np.sqrt(5)
    face = (direction(1) * 2 + direction(2)) / np.sqrt(5)

    def empreinte(soi: ModeleDeTetes, redresse: np.ndarray) -> np.ndarray:
        """La personne 1 de face tire vers le mélange, mais pas tournée."""
        personne, angle = int(redresse[0, 0, 1]), int(redresse[0, 0, 0]) - 100
        return melange if personne == 9 else face if personne == 1 and angle == 0 else vrai(soi, redresse)

    monkeypatch.setattr("core.config.settings.SEUIL_RESSEMBLANCE", 0.5)
    monkeypatch.setattr(ModeleDeTetes, "empreinte", empreinte)
    corps = (await controler(client, photo(0, 9))).json()
    assert corps["verdict"] == "a_verifier"
    assert "visage_incertain" in corps["raisons"]


async def test_refus(client: AsyncClient, modele: ModeleDeTetes, lue: dict[str, Piece | None], monkeypatch: pytest.MonkeyPatch) -> None:
    """Mauvais fichier, défi inventé, clé absente, envoi trop lourd."""
    assert erreur(await controler(client, b"GIF89a"))[:2] == (400, "INVALID_IMAGE_FORMAT")
    assert erreur(await controler(client, photo(0), verso=b"GIF89a"))[:2] == (400, "INVALID_IMAGE_FORMAT")
    assert erreur(await controler(client, photo(0), challenge="x"))[:2] == (400, "INVALID_CHALLENGE")
    monkeypatch.setattr("api.endpoints.identite.MAX_IMAGE_SIZE", 100)
    assert erreur(await controler(client, photo(0)))[:2] == (400, "IMAGE_TOO_LARGE")
    monkeypatch.setattr("core.config.settings.VISAGE_ACCES", "une-cle")
    assert (await client.post("/identite/verifier")).status_code == 401


@pytest.mark.modele
@pytest.mark.parametrize(("nom", "sens"), [("piece_carte.jpg", None), ("piece_passeport.jpg", cv2.ROTATE_90_COUNTERCLOCKWISE)])
def test_vraie_lecture(nom: str, sens: int | None) -> None:
    """Le vrai moteur lit une pièce fictive, penchée ou couchée. Sans ses lignes codées, il répond qu'il ne sait pas."""
    contenu = (PIECES / nom).read_bytes()
    image = cv2.imdecode(np.frombuffer(contenu, np.uint8), cv2.IMREAD_COLOR)
    envoyee = image if sens is None else cv2.rotate(image, sens)
    piece = lire_piece(cv2.imencode(".jpg", envoyee)[1].tobytes(), dt.date(2027, 1, 1))
    assert piece and (piece.nom, piece.prenoms, piece.emetteur) == ("ERIKSSON", "ANNA MARIA", "UTO")
    image[image.shape[0] // 2 :] = 128
    assert lire_piece(cv2.imencode(".jpg", image)[1].tobytes(), dt.date(2027, 1, 1)) is None


@pytest.mark.modele
def test_portrait_et_sa_copie(sample_image_bytes: bytes) -> None:
    """Le grand visage est choisi. Deux visages de même taille sont refusés."""
    from api.endpoints.identite import _comparer
    from core.errors import ErrorCode
    from services.controle_image import ImageRefusee
    from services.face_extractor import analyser_visage, empreinte_du_visage

    visage = cv2.imdecode(np.frombuffer(sample_image_bytes, np.uint8), cv2.IMREAD_COLOR)
    hauteur, largeur = visage.shape[:2]
    for taille in (0.5, 1.0):
        fond = np.full((hauteur, 2 * largeur + 40, 3), 200, np.uint8)
        fond[:, :largeur] = visage
        copie = cv2.resize(visage, None, fx=taille, fy=taille, interpolation=cv2.INTER_AREA)
        fond[: copie.shape[0], largeur + 40 : largeur + 40 + copie.shape[1]] = copie
        contenu = cv2.imencode(".png", fond)[1].tobytes()
        if taille < 1:
            assert _comparer([contenu], [empreinte_du_visage(sample_image_bytes)]) is Visage.IDENTIQUE
        else:
            with pytest.raises(ImageRefusee) as refus:
                analyser_visage(contenu, piece=True)
            assert refus.value.code is ErrorCode.MULTIPLE_FACES
