"""
Tests des secrets obligatoires (E-004) : refus clair, sans jamais afficher un secret.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:24
@ Description: Démarrage refusé si les secrets manquent, sont publics ou trop faibles
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest
from dotenv import dotenv_values

from core.config import ConfigurationRefusee, charger_settings

RACINE = Path(__file__).parents[1]
BON_1 = "Zq8f-premier-secret-de-test-suffisamment-long"
BON_2 = "Lk3v-second-secret-de-test-suffisamment-long"


@pytest.fixture
def charger(monkeypatch):
    """Charge la configuration avec les seules variables fournies, sans lire le .env du poste."""

    def _charger(**variables):
        """Une variable à None est retirée de l'environnement."""
        for nom in ("VISION_SECRET_PART1", "VISION_SECRET_PART2", "ENVIRONMENT"):
            monkeypatch.delenv(nom, raising=False)
        for nom, valeur in variables.items():
            monkeypatch.setenv(nom, valeur)
        return charger_settings(env_file=None)

    return _charger


def test_bons_secrets_acceptes(charger):
    """Deux secrets longs et différents suffisent, et l'environnement par défaut est le plus strict."""
    settings = charger(VISION_SECRET_PART1=BON_1, VISION_SECRET_PART2=BON_2)
    assert settings.VISION_SECRET_PART1 == BON_1
    assert settings.ENVIRONMENT == "production"


@pytest.mark.parametrize(
    ("secrets", "fautif"),
    [
        ({}, "VISION_SECRET_PART1"),
        ({"VISION_SECRET_PART1": BON_1}, "VISION_SECRET_PART2"),
        ({"VISION_SECRET_PART1": "", "VISION_SECRET_PART2": BON_2}, "VISION_SECRET_PART1"),
        ({"VISION_SECRET_PART1": "trop-court", "VISION_SECRET_PART2": BON_2}, "VISION_SECRET_PART1"),
        ({"VISION_SECRET_PART1": " " * 40, "VISION_SECRET_PART2": BON_2}, "VISION_SECRET_PART1"),
    ],
    ids=["aucun", "un-seul", "vide", "court", "espaces"],
)
@pytest.mark.parametrize("environnement", ["development", "production"])
def test_secrets_absents_ou_faibles_refuses(charger, secrets, fautif, environnement):
    """Refus partout, développement compris, en nommant la variable fautive."""
    with pytest.raises(ConfigurationRefusee, match=fautif):
        charger(**secrets, ENVIRONMENT=environnement)


def test_secrets_identiques_refuses(charger):
    """Deux fois le même secret n'en font qu'un."""
    with pytest.raises(ConfigurationRefusee, match="différents"):
        charger(VISION_SECRET_PART1=BON_1, VISION_SECRET_PART2=BON_1)


@pytest.mark.parametrize(
    "public",
    [
        "dev_secret_part1_minimum_32_chars_long",
        "REMPLACE_PAR_UN_SECRET_FORT_GENERE_ALEATOIREMENT_32_CHARS_MIN",
        dotenv_values(RACINE / ".env.example")["VISION_SECRET_PART1"],
        dotenv_values(RACINE / ".env.example")["VISION_SECRET_PART2"],
    ],
    ids=["ancien-defaut", "doc-docker", "exemple-1", "exemple-2"],
)
def test_secret_publie_refuse_en_production(charger, public):
    """Un secret écrit dans le dépôt est connu de tous : toléré en développement seulement."""
    with pytest.raises(ConfigurationRefusee, match="publi"):
        charger(VISION_SECRET_PART1=public, VISION_SECRET_PART2=BON_2, ENVIRONMENT="production")
    assert charger(VISION_SECRET_PART1=public, VISION_SECRET_PART2=BON_2, ENVIRONMENT="development")


def test_environnement_inconnu_refuse(charger):
    """Une faute de frappe ne doit pas désactiver les contrôles de production."""
    with pytest.raises(ConfigurationRefusee, match="ENVIRONMENT"):
        charger(VISION_SECRET_PART1=BON_1, VISION_SECRET_PART2=BON_2, ENVIRONMENT="prod")


def test_secret_jamais_affiche(charger):
    """Ni l'erreur ni la représentation de la configuration ne montrent un secret."""
    with pytest.raises(ConfigurationRefusee) as refus:
        charger(VISION_SECRET_PART1="abc-secret-court", VISION_SECRET_PART2=BON_2)
    assert "abc-secret-court" not in str(refus.value)
    # Aucune erreur attachée : la trace de pydantic afficherait les valeurs reçues
    assert refus.value.__cause__ is None
    assert refus.value.__context__ is None
    assert BON_1 not in repr(charger(VISION_SECRET_PART1=BON_1, VISION_SECRET_PART2=BON_2))


def test_demarrage_refuse_sans_configuration(tmp_path):
    """Un vrai processus, sans .env ni variables, s'arrête avec un message utile."""
    propre = {k: v for k, v in os.environ.items() if not k.startswith("VISION_") and k != "ENVIRONMENT"}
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
