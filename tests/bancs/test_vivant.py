"""
Banc de la preuve de vie : calculs vérifiés à la main, captures gardées et effacées (T-14 phase 3).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:05
@ Description: Taux, barres, accord obligatoire, effacement

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 18:24
"""
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from bancs.vivant import capturer, rejouer
from bancs.vivant.captures import Essai, compter, effacer, garder, relire
from bancs.vivant.mesures import ACCEPTE, Resultat, barre, erreurs, rapport
from bancs.vivant.rejouer import Reference
from core.errors import ErrorCode
from services.controle_image import ImageRefusee
from services.pose import Sens

ORDRES = (Sens.FACE, Sens.GAUCHE, Sens.DROITE, Sens.FACE)


def essai(personne: str = "p01", type_: str = "vraie", contenu: bytes = b"x") -> Essai:
    """@returns un essai de quatre photos identiques"""
    return Essai(personne, type_, ORDRES, (contenu,) * 4)


def test_erreurs_selon_le_type() -> None:
    """Un refus est une erreur pour une vraie personne, une acceptation en est une pour une attaque."""
    resultats = [Resultat("vraie", ACCEPTE)] * 9 + [Resultat("vraie", "FACE_BLURRY")]
    resultats += [Resultat("papier", "WRONG_HEAD_POSITION")] * 3 + [Resultat("papier", ACCEPTE)]
    assert erreurs(resultats, "vraie") == (1, 10)
    assert erreurs(resultats, "papier") == (1, 4)
    assert erreurs(resultats, "ecran") == (0, 0)


@pytest.mark.parametrize(
    ("type_", "nombre", "total", "attendu"),
    [
        ("vraie", 6, 60, "barre tenue"),
        ("vraie", 7, 60, "barre NON tenue"),
        ("papier", 0, 60, "barre tenue"),
        ("papier", 1, 600, "barre NON tenue"),
        # Zéro erreur sur trop peu d'essais ne prouve rien
        ("ecran", 0, 59, "pas assez d'essais : 59 sur 60"),
        ("video", 60, 60, "sans barre"),
    ],
)
def test_barres(type_: str, nombre: int, total: int, attendu: str) -> None:
    """Les barres de D-051, à leur limite exacte."""
    assert barre(type_, nombre, total) == attendu


def test_rapport_sans_code_de_personne() -> None:
    """Le rapport donne taux, marge et raisons des refus. 0 sur 60 veut dire moins de 6 % environ."""
    texte = "\n".join(rapport([Resultat("papier", "WRONG_HEAD_POSITION")] * 60))
    assert "photo imprimée acceptée : 0 sur 60, soit 0.0% (entre 0.0% et 6.0%) : barre tenue" in texte
    assert "WRONG_HEAD_POSITION : 60" in texte
    assert "vraie personne refusée : aucun essai" in texte


def test_garder_relire_effacer(tmp_path: Path) -> None:
    """Les captures d'une personne partent toutes, et seulement les siennes."""
    premier = garder(essai(contenu=b"a"), tmp_path)
    garder(essai(type_="papier"), tmp_path)
    garder(essai("p02"), tmp_path)
    # Essai coupé avant la fin : ignoré
    (tmp_path / "p02" / "vraie" / "coupe").mkdir()
    assert essai(contenu=b"a") in list(relire(tmp_path))
    assert compter(list(relire(tmp_path))) == {"vraie": 2, "papier": 1, "ecran": 0, "video": 0}
    assert effacer("p01", tmp_path) == 2
    assert not premier.exists()
    assert [e.personne for e in relire(tmp_path)] == ["p02"]
    assert effacer("p01", tmp_path) == 0


@pytest.mark.parametrize("code", ["../p01", "p1", "Awa", "", "p01/", "p001"])
def test_code_de_personne_strict(tmp_path: Path, code: str) -> None:
    """Le code sert de nom de dossier : ni chemin ni nom de personne."""
    (tmp_path / "temoin").mkdir()
    with pytest.raises(ValueError, match="p01"):
        garder(essai(code), tmp_path)
    with pytest.raises(ValueError, match="p01"):
        effacer(code, tmp_path)
    assert [d.name for d in tmp_path.iterdir()] == ["temoin"]


def test_accord_obligatoire(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Sans accord, rien n'est écrit. Avec, quatre photos et les mouvements."""
    monkeypatch.setattr(capturer, "DOSSIER", tmp_path)
    page = TestClient(capturer.serveur)
    assert "Vérifier mon visage" in page.get("/").text

    def envoyer(**champs: str) -> int:
        """@returns le statut de la réponse"""
        return int(page.post(
            "/essais",
            data={"accord": "true", "personne": "p01", "type_essai": "vraie", "ordres": [o.value for o in ORDRES]} | champs,
            files=[("photos", (f"{i}.jpg", b"x", "image/jpeg")) for i in range(4)],
        ).status_code)

    assert envoyer(accord="false") == 400
    assert envoyer(personne="../../ailleurs") == 400
    assert envoyer(type_essai="autre") == 400
    assert list(tmp_path.iterdir()) == []
    assert envoyer() == 201
    assert page.get("/essais").json()["vraie"] == 1


def test_rejouer_enregistre_la_vraie_personne(monkeypatch: pytest.MonkeyPatch) -> None:
    """Une attaque est comparée à la vraie personne, même si elle a été capturée avant."""
    axes = np.eye(128, dtype=np.float32)

    def verifier(photos: tuple[bytes, ...], ordres: tuple[Sens, ...]) -> list[Reference]:
        """La première photo dit qui est là, ou que la photo est refusée."""
        if photos[0] == b"flou":
            raise ImageRefusee(ErrorCode.FACE_BLURRY, 1)
        return [axes[photos[0][0]]] * 4

    monkeypatch.setattr(rejouer, "verifier_photos", verifier)
    monkeypatch.setattr(rejouer, "controler_image", lambda photo: None)
    resultats = rejouer.rejouer(
        [
            essai(type_="papier", contenu=b"\x02"),
            essai(type_="video", contenu=b"\x01"),
            essai(contenu=b"flou"),
            essai(contenu=b"\x01"),
            essai(contenu=b"\x01"),
            essai(contenu=b"\x02"),
        ]
    )
    assert resultats == [
        Resultat("vraie", "FACE_BLURRY"),
        Resultat("vraie", ACCEPTE),
        Resultat("vraie", ACCEPTE),
        Resultat("vraie", "AUTRE_PERSONNE"),
        Resultat("papier", "AUTRE_PERSONNE"),
        Resultat("video", ACCEPTE),
    ]

    # Personne non enregistrée : une attaque ne sert jamais de référence à la suivante
    inconnu = [essai("p02", "papier", b"\x01"), essai("p02", "papier", b"\x02")]
    assert rejouer.rejouer(inconnu) == [Resultat("papier", ACCEPTE)] * 2


def test_guide_et_page_servis() -> None:
    """La page et ses fichiers sont servis, et un fichier inutilisable envoyé au guide est refusé."""
    page = TestClient(capturer.serveur)
    for adresse in ("/", "/style.css", "/principal.js", "/camera.js", "/son.js", "/api.js"):
        assert page.get(adresse).status_code == 200
    assert page.get("/../capturer.py").status_code == 404
    assert page.post("/guide", files={"photo": ("a.jpg", b"faux", "image/jpeg")}).status_code == 400
    lourde = page.post("/guide", files={"photo": ("a.jpg", bytes(capturer.IMAGE_MAX + 1), "image/jpeg")})
    assert (lourde.status_code, lourde.json()["detail"]) == (400, "Image trop lourde")
