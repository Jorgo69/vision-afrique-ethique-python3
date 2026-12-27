"""
Tests unitaires des tokens de visage (security.py), sans modèle ni HTTP.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 12:46
@ Description: Chiffrement, falsification, changement de clé, seuil de ressemblance

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 18:12

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 09:27
"""
import re
import secrets

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

import security
from core.config import settings
from security import TokenRefuse, chiffrer_empreinte, dechiffrer_empreinte, meme_personne


@pytest.fixture
def empreinte():
    """Empreinte de longueur 1, reproductible grâce à une graine fixe."""
    vecteur = np.random.default_rng(42).normal(size=128).astype(np.float32)
    return vecteur / np.linalg.norm(vecteur)


def refuse(token):
    """Vérifie qu'un token est refusé."""
    with pytest.raises(TokenRefuse):
        dechiffrer_empreinte(token)


def test_aller_retour(empreinte):
    """Le serveur retrouve l'empreinte, sans perte qui compte pour la ressemblance."""
    retrouvee = dechiffrer_empreinte(chiffrer_empreinte(empreinte))
    assert retrouvee @ empreinte == pytest.approx(1, abs=1e-4)


def test_deux_tokens_differents_pour_la_meme_photo(empreinte):
    """Deux bases volées ne permettent pas de voir qu'une personne est dans les deux."""
    tokens = {chiffrer_empreinte(empreinte) for _ in range(20)}
    assert len(tokens) == 20
    # Même longueur et même en-tête : rien d'autre ne distingue deux personnes
    assert len({len(token) for token in tokens}) == 1


def test_rien_de_lisible_dans_le_token(empreinte):
    """Ni l'empreinte ni la clé, même en partie (E-006)."""
    from base64 import urlsafe_b64decode

    token = chiffrer_empreinte(empreinte)
    contenu = urlsafe_b64decode(token.rsplit(".", 1)[1] + "=")
    assert empreinte.astype("<f2").tobytes()[:8] not in contenu
    assert bytes(range(32))[:4] not in contenu
    assert settings.VISAGE_CLE[:6] not in token


def test_chaque_caractere_modifie_est_refuse(empreinte):
    """Changer un seul caractère, n'importe où, suffit à être refusé."""
    token = chiffrer_empreinte(empreinte)
    for position, lettre in enumerate(token):
        refuse(token[:position] + ("B" if lettre == "A" else "A") + token[position + 1 :])


def test_une_seule_ecriture_par_token(empreinte):
    """Le dernier caractère a 2 bits inutilisés : les 3 autres écritures du même contenu sont refusées."""
    lettres = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
    token = chiffrer_empreinte(empreinte)
    rang = lettres.index(token[-1])
    for ecart in (1, 2, 3):
        refuse(token[:-1] + lettres[rang ^ ecart])


def test_token_coupe_rallonge_ou_melange(empreinte):
    """Ni morceau, ni ajout, ni en-tête d'un autre format."""
    token = chiffrer_empreinte(empreinte)
    entete, contenu = token.rsplit(".", 1)
    for faux in (token[:-1], token + "A", token + "\n", " " + token, contenu, entete, token.replace("v1", "v2"), token * 2):
        refuse(faux)


def test_en_tete_protege(empreinte, monkeypatch):
    """Un token d'un ancien modèle ne peut pas être présenté comme venant du nouveau."""
    token = chiffrer_empreinte(empreinte)
    ancien = security.MODELE
    monkeypatch.setattr(security, "MODELE", "nouveau-modele")
    refuse(token)
    refuse(token.replace(ancien, "nouveau-modele"))


def test_changement_de_cle(empreinte, monkeypatch):
    """L'ancienne clé lit encore ses tokens tant qu'elle est déclarée, et ne sert plus à en créer."""
    ancienne, nouvelle = settings.VISAGE_CLE, secrets.token_urlsafe(32)
    ancien_token = chiffrer_empreinte(empreinte)

    monkeypatch.setattr(settings, "VISAGE_CLE", nouvelle)
    refuse(ancien_token)

    monkeypatch.setattr(settings, "VISAGE_CLES_ANCIENNES", f"{secrets.token_urlsafe(32)}, {ancienne}")
    assert dechiffrer_empreinte(ancien_token) @ empreinte > 0.99
    nouveau_token = chiffrer_empreinte(empreinte)

    monkeypatch.setattr(settings, "VISAGE_CLES_ANCIENNES", "")
    assert dechiffrer_empreinte(nouveau_token) @ empreinte > 0.99
    refuse(ancien_token)


@pytest.mark.parametrize("token", ["", "abc", "$argon2id$v=19$m=65536,t=2,p=4$AAAA$AAAA", "' OR 1=1 --", "v1.é.a.b", "A" * 10_000_000])
def test_token_quelconque_refuse(token):
    """Un ancien token Argon2, une injection ou un texte énorme sont refusés sans autre erreur."""
    refuse(token)


@given(st.text(max_size=100))
def test_aucun_texte_fabrique_accepte(texte):
    """Aucun texte ne passe, et aucun ne provoque d'autre erreur, même avec un en-tête juste."""
    refuse(texte)
    entete = chiffrer_empreinte(np.ones(128, np.float32)).rsplit(".", 1)[0]
    refuse(f"{entete}.{texte}")


def test_forme_du_token(empreinte):
    """Format annoncé dans la documentation : version, modèle, repère de clé, contenu."""
    assert re.fullmatch(r"v1\.sface-2021dec\.[0-9a-f]{8}\.[A-Za-z0-9_-]{379}", chiffrer_empreinte(empreinte))


def test_seuil(monkeypatch):
    """Même personne à partir du seuil, égalité comprise."""
    reference = np.eye(1, 128, dtype=np.float32)[0]

    def ressemblant(score):
        """Fabrique une empreinte qui ressemble à la référence de ce score."""
        vecteur = np.zeros(128, np.float32)
        vecteur[:2] = score, (1 - score**2) ** 0.5
        return vecteur

    monkeypatch.setattr(settings, "SEUIL_RESSEMBLANCE", 0.5)
    assert meme_personne(reference, ressemblant(0.5)) is True
    assert meme_personne(reference, ressemblant(0.499)) is False
    assert meme_personne(reference, ressemblant(-1)) is False
