"""
Tests unitaires du hachage des empreintes (security.py), sans modèle ni HTTP.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 12:46
@ Description: Vérifie hash_embedding et verify_token sur des vecteurs fabriqués
"""
import numpy as np
import pytest

from core.config import settings
from security import hash_embedding, verify_token


@pytest.fixture
def empreinte() -> list[float]:
    """Vecteur de 512 valeurs, reproductible grâce à une graine fixe."""
    return np.random.default_rng(42).normal(size=512).tolist()


def test_meme_empreinte_acceptee(empreinte):
    """Une empreinte est acceptée par son propre token."""
    assert verify_token(empreinte, hash_embedding(empreinte)) is True


def test_empreinte_differente_refusee(empreinte):
    """L'empreinte d'une autre personne est refusée."""
    autre = [-valeur for valeur in empreinte]
    assert verify_token(autre, hash_embedding(empreinte)) is False


def test_ecart_minuscule_refuse(empreinte):
    """
    Un écart infime sur une seule valeur suffit à être refusé.

    C'est la cause du défaut E-001 : le hachage exige l'égalité exacte.
    """
    voisine = [empreinte[0] + 0.001, *empreinte[1:]]
    assert verify_token(voisine, hash_embedding(empreinte)) is False


@pytest.mark.parametrize("token", ["", "abc", "$argon2id$abime", "' OR 1=1 --"])
def test_token_abime_refuse(empreinte, token):
    """Un token vide, tronqué ou injecté est refusé sans exception."""
    assert verify_token(empreinte, token) is False


def test_token_lie_au_secret(empreinte, monkeypatch):
    """Un token créé avec un autre secret serveur est refusé."""
    token = hash_embedding(empreinte)
    monkeypatch.setattr(settings, "VISION_SECRET_PART1", "un_autre_secret_de_test_assez_long")
    assert verify_token(empreinte, token) is False
