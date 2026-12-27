"""
Tests des secrets obligatoires (E-004) : refus clair, sans jamais afficher un secret.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:24
@ Description: Démarrage refusé si les secrets manquent, sont publics ou trop faibles

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 11:15
"""
import os
import secrets
import subprocess
import sys
from pathlib import Path

import pytest
from dotenv import dotenv_values

from core.config import ConfigurationRefusee, charger_settings

RACINE = Path(__file__).parents[1]
BON_1 = "Zq8f-premier-secret-de-test-suffisamment-long"
BON_2 = secrets.token_urlsafe(32)
ACCES = secrets.token_urlsafe(32)


@pytest.fixture
def charger(monkeypatch):
    """Charge la configuration avec les seules variables fournies, sans lire le .env du poste."""

    def _charger(**variables):
        """Une variable à None est retirée de l'environnement."""
        for nom in ("VISION_SECRET_PART1", "VISAGE_CLE", "VISAGE_CLES_ANCIENNES", "VISAGE_ACCES", "ENVIRONMENT"):
            monkeypatch.delenv(nom, raising=False)
        for nom, valeur in ({"VISAGE_ACCES": ACCES} | variables).items():
            monkeypatch.setenv(nom, valeur)
        return charger_settings(env_file=None)

    return _charger


def test_bons_secrets_acceptes(charger):
    """Deux secrets longs et différents suffisent, et l'environnement par défaut est le plus strict."""
    settings = charger(VISION_SECRET_PART1=BON_1, VISAGE_CLE=BON_2)
    assert settings.VISION_SECRET_PART1 == BON_1
    assert settings.ENVIRONMENT == "production"


@pytest.mark.parametrize(
    ("variables", "fautif"),
    [
        ({}, "VISION_SECRET_PART1"),
        ({"VISION_SECRET_PART1": BON_1}, "VISAGE_CLE"),
        ({"VISION_SECRET_PART1": "", "VISAGE_CLE": BON_2}, "VISION_SECRET_PART1"),
        ({"VISION_SECRET_PART1": "trop-court", "VISAGE_CLE": BON_2}, "VISION_SECRET_PART1"),
        ({"VISION_SECRET_PART1": " " * 40, "VISAGE_CLE": BON_2}, "VISION_SECRET_PART1"),
    ],
    ids=["aucun", "un-seul", "vide", "court", "espaces"],
)
@pytest.mark.parametrize("environnement", ["development", "production"])
def test_secrets_absents_ou_faibles_refuses(charger, variables, fautif, environnement):
    """Refus partout, développement compris, en nommant la variable fautive."""
    with pytest.raises(ConfigurationRefusee, match=fautif):
        charger(**variables, ENVIRONMENT=environnement)


def test_secrets_identiques_refuses(charger):
    """Deux fois le même secret n'en font qu'un."""
    with pytest.raises(ConfigurationRefusee, match="différents"):
        charger(VISION_SECRET_PART1=BON_2, VISAGE_CLE=BON_2)


@pytest.mark.parametrize(
    "public",
    [
        "dev_secret_part1_minimum_32_chars_long",
        "REMPLACE_PAR_UN_SECRET_FORT_GENERE_ALEATOIREMENT_32_CHARS_MIN",
        dotenv_values(RACINE / ".env.example")["VISION_SECRET_PART1"],
    ],
    ids=["ancien-defaut", "doc-docker", "exemple"],
)
def test_secret_publie_refuse_en_production(charger, public):
    """Un secret écrit dans le dépôt est connu de tous : toléré en développement seulement."""
    with pytest.raises(ConfigurationRefusee, match="publi"):
        charger(VISION_SECRET_PART1=public, VISAGE_CLE=BON_2, ENVIRONMENT="production")
    assert charger(VISION_SECRET_PART1=public, VISAGE_CLE=BON_2, ENVIRONMENT="development")


MAUVAISES_CLES = {
    "absente": None,
    "vide": "",
    "courte": BON_2[:-1],
    "longue": BON_2 + "A",
    "phrase": "une phrase de quarante trois caracteres !!!",
    "unie": "A" * 43,
    "motif": "QUJD" * 10 + "QUI",
    "exemple": dotenv_values(RACINE / ".env.example")["VISAGE_CLE"],
}


@pytest.mark.parametrize("cle", MAUVAISES_CLES.values(), ids=MAUVAISES_CLES)
@pytest.mark.parametrize("environnement", ["development", "production"])
def test_cle_faible_refusee(charger, cle, environnement):
    """La clé protège des visages : seule une vraie clé au hasard est acceptée, même en développement."""
    variables = {} if cle is None else {"VISAGE_CLE": cle}
    with pytest.raises(ConfigurationRefusee, match="VISAGE_CLE") as refus:
        charger(VISION_SECRET_PART1=BON_1, ENVIRONMENT=environnement, **variables)
    assert not cle or cle not in str(refus.value)


@pytest.mark.parametrize("acces", ["", " ", "trop-court", "A" * 43, BON_2, f"{ACCES},", f"{ACCES},{BON_2}"])
def test_acces_au_visage_obligatoire_en_production(charger, acces):
    """Absente, faible ou identique à la clé qui chiffre les visages : démarrage refusé."""
    with pytest.raises(ConfigurationRefusee, match="VISAGE_ACCES") as refus:
        charger(VISION_SECRET_PART1=BON_1, VISAGE_CLE=BON_2, VISAGE_ACCES=acces, ENVIRONMENT="production")
    assert BON_2 not in str(refus.value) and ACCES not in str(refus.value)


def test_acces_facultatif_en_developpement(charger):
    """Essayer l'API chez soi reste simple, mais une clé mal écrite est refusée partout."""
    bons = {"VISION_SECRET_PART1": BON_1, "VISAGE_CLE": BON_2, "ENVIRONMENT": "development"}
    assert charger(**bons, VISAGE_ACCES="").acces_visage() == []
    autre = secrets.token_urlsafe(32)
    assert charger(**bons, VISAGE_ACCES=f"{ACCES}, {autre}").acces_visage() == [ACCES, autre]
    assert ACCES not in repr(charger(**bons))
    with pytest.raises(ConfigurationRefusee, match="VISAGE_ACCES"):
        charger(**bons, VISAGE_ACCES="trop-court")


def test_anciennes_cles_controlees_aussi(charger):
    """Une faute dans une ancienne clé se voit au démarrage, pas quand un utilisateur est refusé."""
    bons = {"VISION_SECRET_PART1": BON_1, "VISAGE_CLE": BON_2}
    autre = secrets.token_urlsafe(32)
    assert charger(**bons).VISAGE_CLES_ANCIENNES == ""
    assert charger(**bons, VISAGE_CLES_ANCIENNES=f"{autre}, {secrets.token_urlsafe(32)}")
    with pytest.raises(ConfigurationRefusee, match="VISAGE_CLES_ANCIENNES") as refus:
        charger(**bons, VISAGE_CLES_ANCIENNES=f"{autre},{autre[:-3]}")
    assert autre[:-3] not in str(refus.value)


@pytest.mark.parametrize("seuil", ["0", "0.2", "1", "nan"])
def test_seuil_dangereux_refuse(charger, monkeypatch, seuil):
    """Un seuil trop bas accepterait des inconnus au-delà de la barre de D-044."""
    monkeypatch.setenv("SEUIL_RESSEMBLANCE", seuil)
    with pytest.raises(ConfigurationRefusee, match="SEUIL_RESSEMBLANCE"):
        charger(VISION_SECRET_PART1=BON_1, VISAGE_CLE=BON_2)


def test_environnement_inconnu_refuse(charger):
    """Une faute de frappe ne doit pas désactiver les contrôles de production."""
    with pytest.raises(ConfigurationRefusee, match="ENVIRONMENT"):
        charger(VISION_SECRET_PART1=BON_1, VISAGE_CLE=BON_2, ENVIRONMENT="prod")


def test_secret_jamais_affiche(charger):
    """Ni l'erreur ni la représentation de la configuration ne montrent un secret."""
    with pytest.raises(ConfigurationRefusee) as refus:
        charger(VISION_SECRET_PART1="abc-secret-court", VISAGE_CLE=BON_2)
    assert "abc-secret-court" not in str(refus.value)
    # Aucune erreur attachée : la trace de pydantic afficherait les valeurs reçues
    assert refus.value.__cause__ is None
    assert refus.value.__context__ is None
    affichee = repr(charger(VISION_SECRET_PART1=BON_1, VISAGE_CLE=BON_2, VISAGE_CLES_ANCIENNES=secrets.token_urlsafe(32)))
    assert BON_1 not in affichee
    assert BON_2 not in affichee
    assert "CLES_ANCIENNES" not in affichee


def test_demarrage_refuse_sans_configuration(tmp_path):
    """Un vrai processus, sans .env ni variables, s'arrête avec un message utile."""
    propre = {k: v for k, v in os.environ.items() if not k.startswith(("VISION_", "VISAGE_")) and k != "ENVIRONMENT"}
    resultat = subprocess.run(
        [sys.executable, "-c", "import core.config"],
        cwd=tmp_path,
        env={**propre, "PYTHONPATH": str(RACINE)},
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert resultat.returncode != 0
    assert "VISION_SECRET_PART1" in resultat.stderr
    assert "token_urlsafe" in resultat.stderr
