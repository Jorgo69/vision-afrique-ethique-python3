"""
Fichiers de modèles : vérifiés au démarrage, jamais téléchargés en cachette (T-13 phase 2).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 08:57
@ Description: Modèle absent, modifié, coupé ; démarrage refusé

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 16:55
"""
import hashlib
import io
import re

import pytest

from services import modeles

BON = b"modele"


@pytest.fixture
def fichier():
    """Modèle factice dont l'empreinte est connue."""
    return modeles.Fichier("essai.onnx", "https://exemple.invalid/essai", hashlib.sha256(BON).hexdigest())


@pytest.fixture
def reseau(monkeypatch):
    """Remplace le téléchargement : renvoie une fonction qui fixe la réponse, et la liste des appels."""
    appels = []

    def repondre(contenu):
        """Fixe ce que le réseau renverra."""
        monkeypatch.setattr(modeles, "_ouvrir", lambda url: appels.append(url) or io.BytesIO(contenu))

    repondre(BON)
    return repondre, appels


def test_telechargement_verifie(tmp_path, fichier, reseau):
    """Un fichier modifié en route n'est jamais gardé. Un bon fichier n'est pris qu'une fois."""
    repondre, appels = reseau
    repondre(b"pirate")
    with pytest.raises(modeles.ModeleRefuse):
        modeles.obtenir(fichier, tmp_path)
    assert list(tmp_path.rglob("*")) == []

    repondre(BON)
    assert modeles.obtenir(fichier, tmp_path / "neuf").read_bytes() == BON
    modeles.obtenir(fichier, tmp_path / "neuf")
    assert len(appels) == 2


@pytest.mark.parametrize("contenu", [None, b"pirate", BON[:3]], ids=["absent", "modifie", "coupe"])
def test_verification_sans_telechargement(tmp_path, fichier, reseau, contenu):
    """L'API refuse le fichier et dit quoi faire, sans appeler le réseau."""
    if contenu is not None:
        (tmp_path / fichier.nom).write_bytes(contenu)
    with pytest.raises(modeles.ModeleRefuse, match=re.escape("python -m services.installer")):
        modeles.verifier(fichier, tmp_path)
    assert reseau[1] == []


@pytest.mark.parametrize("paresseux", [True, False])
async def test_demarrage_refuse_sans_modele(tmp_path, monkeypatch, paresseux):
    """Modèle abîmé : l'API s'arrête au démarrage, même si elle ne le charge que plus tard."""
    from app import app, lifespan, settings
    from services import face_extractor

    monkeypatch.setattr(face_extractor, "MODELE", None)
    monkeypatch.setattr(modeles, "DOSSIER", tmp_path)
    monkeypatch.setattr(settings, "LAZY_LOAD_MODEL", paresseux)
    with pytest.raises(modeles.ModeleRefuse):
        async with lifespan(app):
            pass
