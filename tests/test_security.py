"""
Tests unitaires du hachage des empreintes (security.py), sans modèle ni HTTP.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 12:46
@ Description: Vérifie hash_embedding et verify_token sur des vecteurs fabriqués

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 18:12
"""
import numpy as np
import pytest

import security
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


# Sel et condensé de la bonne longueur : seuls les réglages sont piégés
_FIN = "$" + "A" * 22 + "$" + "A" * 43


@pytest.mark.parametrize(
    "token",
    [
        "$argon2id$v=19$m=65536,t=4000,p=4" + _FIN,
        "$argon2id$v=19$m=4194304,t=2,p=4" + _FIN,
        "$argon2id$v=19$m=65536,t=2,p=64" + _FIN,
        "$argon2id$v=19$m=65536,t=20,p=4" + _FIN,
        "$argon2id$v=16$m=65536,t=2,p=4" + _FIN,
        "$argon2i$v=19$m=65536,t=2,p=4" + _FIN,
        "$argon2id$v=19$m=65536,t=2,p=4" + _FIN + "A" * 1000,
        "$argon2id$v=19$m=65536,t=2,p=4" + _FIN + "\n",
        "$argon2id$v=19$m=65536,t=2,p=4$é" + _FIN,
    ],
    ids=["temps", "memoire", "fils", "temps-x10", "version", "variante", "trop-long", "saut-de-ligne", "accent"],
)
def test_token_piege_refuse_sans_calcul(empreinte, monkeypatch, token):
    """Un token aux réglages étrangers est refusé avant tout calcul Argon2 (E-009)."""
    calculs = []

    class Espion:
        """Remplace Argon2 : note chaque calcul au lieu de le faire."""

        def verify(self, *args):
            """Enregistre l'appel."""
            calculs.append(args)

    monkeypatch.setattr(security, "ph", Espion())
    assert verify_token(empreinte, token) is False
    assert calculs == []


def test_panne_inconnue_jamais_masquee(empreinte, monkeypatch):
    """Une panne imprévue remonte, au lieu de passer pour un visage différent."""
    token = hash_embedding(empreinte)

    class EnPanne:
        """Remplace Argon2 par une version en panne."""

        def verify(self, *args):
            """Imite une panne sans rapport avec le token."""
            raise OSError("panne")

    monkeypatch.setattr(security, "ph", EnPanne())
    with pytest.raises(OSError, match="panne"):
        verify_token(empreinte, token)
