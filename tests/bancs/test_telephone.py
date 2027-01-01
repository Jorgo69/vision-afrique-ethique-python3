"""
Page de capture ouverte à un téléphone : code obligatoire, certificat, code QR lisible (T-21).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 18:01
@ Description: Personne n'entre sans le code, même sur le même Wi-Fi
"""
import re
from pathlib import Path

import cv2
import numpy as np
import pytest
from cryptography import x509
from cryptography.hazmat.primitives.serialization import load_pem_private_key
from fastapi.testclient import TestClient

from bancs.vivant import capturer
from bancs.vivant.telephone import Porte, adresse_locale, creer_certificat, dessiner_qr

CODE = "code-des-tests"


@pytest.fixture
def telephone() -> TestClient:
    """@returns un téléphone qui n'a pas encore lu le code QR"""
    return TestClient(Porte(capturer.serveur, CODE), base_url="https://testserver")


@pytest.mark.parametrize("chemin", ["/", "/?code=", "/?code=faux", "/?code=é", "/essais", f"/essais?code={CODE}", "/api/health"])
def test_rien_sans_le_code(telephone: TestClient, chemin: str) -> None:
    """Un autre appareil du Wi-Fi ne voit ni la page, ni l'API."""
    reponse = telephone.get(chemin)
    assert reponse.status_code == 403
    assert "set-cookie" not in reponse.headers


@pytest.mark.parametrize("cookie", ["essai=faux", "essai=", "autre=code-des-tests", "essai=\xe9", ";;=,"])
def test_faux_cookie_refuse(telephone: TestClient, cookie: str) -> None:
    """Un cookie faux ou mal écrit est refusé, sans panne."""
    assert telephone.get("/essais", headers={"Cookie": cookie.encode("latin-1")}).status_code == 403


def test_le_lien_ouvre_tout_ensuite(telephone: TestClient) -> None:
    """Le lien dépose un cookie protégé, qui suffit ensuite pour la page et l'API."""
    reponse = telephone.get(f"/?code={CODE}")
    assert reponse.status_code == 200 and "Vérifier mon visage" in reponse.text
    for protection in ("HttpOnly", "Secure", "SameSite=Strict"):
        assert protection in reponse.headers["set-cookie"]
    assert telephone.get("/essais").status_code == 200
    assert telephone.get("/api/health").status_code == 200


def test_certificat_pour_cette_adresse(tmp_path: Path) -> None:
    """Le certificat porte l'adresse du PC, et sa clé n'est lisible que par l'utilisateur."""
    fichier, cle = creer_certificat("192.168.1.20", tmp_path)
    certificat = x509.load_pem_x509_certificate(fichier.read_bytes())
    noms = certificat.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    assert [str(a) for a in noms.get_values_for_type(x509.IPAddress)] == ["192.168.1.20"]
    assert load_pem_private_key(cle.read_bytes(), None).public_key() == certificat.public_key()
    assert cle.stat().st_mode & 0o077 == 0


def test_code_qr_lisible() -> None:
    """Le dessin du terminal, relu comme une image, redonne le lien."""
    lien = "https://192.168.100.200:8020/?code=Ab3_-xYz0123456789abcd"
    lignes = re.sub(r"\033\[[0-9;]*m", "", dessiner_qr(lien)).split("\n")
    dessus = np.array([[signe in "▀█" for signe in ligne] for ligne in lignes])
    dessous = np.array([[signe in "▄█" for signe in ligne] for ligne in lignes])
    carres = np.stack([dessus, dessous], axis=1).reshape(-1, len(lignes[0]))
    image = np.where(carres, 0, 255).astype(np.uint8).repeat(8, axis=0).repeat(8, axis=1)
    assert cv2.QRCodeDetector().detectAndDecode(image)[0] == lien


def test_adresse_locale() -> None:
    """L'adresse est celle d'un réseau, pas celle que seul le PC peut joindre."""
    try:
        adresse = adresse_locale()
    except OSError:
        pytest.skip("Aucun réseau sur cette machine")
    assert re.fullmatch(r"[0-9]+(\.[0-9]+){3}", adresse) and not adresse.startswith("127.")
