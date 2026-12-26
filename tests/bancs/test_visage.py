"""
Mesures du banc visage, vérifiées à la main (T-13 phase 1).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 23:53
@ Description: Taux d'erreur, seuil, marge d'incertitude, fichiers de modèles
"""
import hashlib
from pathlib import Path

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from bancs.visage import modeles
from bancs.visage.comparer import personnes, rapport
from bancs.visage.mesures import Empreintes, marge, refus, ressemblances, seuil_pour, taux_acceptes


def test_ressemblances_calculees_a_la_main() -> None:
    """Deux personnes, deux photos chacune, sur des vecteurs simples."""
    # Awa : même direction. Bio : 60 degrés entre ses deux photos, donc 0,5
    empreintes: Empreintes = {
        "a": [np.array([1.0, 0.0]), np.array([3.0, 0.0])],
        "b": [np.array([0.0, 2.0]), np.array([np.sqrt(3) / 2, 0.5])],
    }
    memes, autres = ressemblances(empreintes)
    assert sorted(memes) == pytest.approx([0.5, 1.0])
    # Une seule paire entre deux personnes : la première photo de chacune
    assert list(autres) == pytest.approx([0.0])


def test_photo_sans_visage_compte_comme_un_echec() -> None:
    """L'ignorer donnerait un modèle parfait à force de ne rien trouver."""
    visage = np.array([1.0, 0.0])
    memes, autres = ressemblances({"a": [visage, None], "b": [None, visage], "c": [visage, visage]})
    assert sorted(memes) == pytest.approx([-1.0, -1.0, 1.0])
    # b n'a pas de première photo utilisable : seule la paire a-c existe
    assert list(autres) == pytest.approx([1.0])


def test_toutes_les_photos_d_une_personne_sont_comparees() -> None:
    """Quatre photos donnent six paires."""
    memes, _ = ressemblances({"a": [np.array([1.0, 0.0])] * 4})
    assert len(memes) == 6


def test_seuil_et_taux_a_la_main() -> None:
    """Sur 10 paires, accepter 1 fois sur 10 : le seuil passe juste au-dessus du deuxième score."""
    autres = np.arange(10) / 10
    seuil = seuil_pour(autres, 0.1)
    assert taux_acceptes(autres, seuil) == pytest.approx(0.1)
    assert 0.8 < seuil <= 0.9
    assert taux_acceptes(autres, seuil_pour(autres, 0.0)) == 0.0
    assert refus(np.array([0.2, 0.85, 0.95, 0.99]), 0.9) == (2, 4)


def test_scores_egaux_jamais_acceptes_a_moitie() -> None:
    """Des scores identiques sont tous acceptés ou tous refusés : le taux demandé n'est jamais dépassé."""
    autres = np.array([0.5] * 5 + [0.1] * 5)
    assert taux_acceptes(autres, seuil_pour(autres, 0.2)) == 0.0


@given(
    st.lists(st.floats(-1, 1, allow_nan=False, width=32), min_size=1, max_size=200),
    st.floats(0, 1, allow_nan=False),
)
def test_seuil_ne_depasse_jamais_le_taux(scores: list[float], taux: float) -> None:
    """Quels que soient les scores, le seuil respecte le taux demandé."""
    autres = np.array(scores)
    assert taux_acceptes(autres, seuil_pour(autres, taux)) <= taux


def test_score_egal_au_seuil_accepte() -> None:
    """Le seuil lui-même est accepté, pour les deux sortes de paires."""
    scores = np.array([0.4, 0.5])
    assert taux_acceptes(scores, 0.5) == 0.5
    assert refus(scores, 0.5) == (1, 2)


def test_seuil_arrondi_vers_le_haut_corrige() -> None:
    """Un taux juste sous 5/6 n'autorise que 4 paires sur 6, même si la multiplication arrondit à 5."""
    taux = float(np.nextafter(5 / 6, 0))
    autres = np.arange(6) / 10
    assert taux_acceptes(autres, seuil_pour(autres, taux)) == pytest.approx(4 / 6)


def test_rapport_compte_les_photos_sans_visage_et_ne_cite_personne() -> None:
    """Le résultat montre les échecs de détection, jamais les noms des personnes."""
    un, deux = np.array([1.0, 0.0]), np.array([0.0, 1.0])
    lignes = "\n".join(rapport({"Awa": [un, un], "Bio": [deux, None]}, 0.5))
    assert "photos sans visage trouvé : 1" in lignes
    assert "même personne refusée : 1 sur 2" in lignes
    assert "barres atteintes : non" in lignes
    assert "Awa" not in lignes
    assert "Bio" not in lignes


def test_personnes_avec_une_seule_photo_ecartees(tmp_path: Path) -> None:
    """Une seule photo ne permet aucune comparaison. Les autres fichiers sont ignorés."""
    for nom in ("p1/a.jpg", "p1/b.PNG", "p1/c.jpg", "p1/notes.txt", "p2/a.jpg", "p2/notes.txt"):
        (tmp_path / nom).parent.mkdir(exist_ok=True)
        (tmp_path / nom).touch()
    assert [[p.name for p in groupe] for groupe in personnes(tmp_path, 2, 10)] == [["a.jpg", "b.PNG"]]


def test_marge_connue() -> None:
    """Valeurs de référence de l'intervalle de Wilson à 95 %."""
    assert marge(0, 100) == pytest.approx((0.0, 0.0370), abs=1e-4)
    assert marge(5, 100) == pytest.approx((0.0215, 0.1118), abs=1e-4)
    with pytest.raises(ValueError, match="paire"):
        marge(0, 0)


def test_modele_modifie_refuse(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Un fichier dont l'empreinte est fausse n'est ni utilisé ni gardé."""
    bon = b"modele"
    fichier = modeles.Fichier("essai.onnx", "https://exemple.invalid/essai", hashlib.sha256(bon).hexdigest())
    monkeypatch.setattr(modeles, "_telecharger", lambda url: b"pirate")
    with pytest.raises(modeles.ModeleRefuse):
        modeles.obtenir(fichier, tmp_path)
    assert list(tmp_path.iterdir()) == []

    monkeypatch.setattr(modeles, "_telecharger", lambda url: bon)
    chemin = modeles.obtenir(fichier, tmp_path)
    assert chemin.read_bytes() == bon

    # Déjà présent mais modifié depuis : refusé aussi
    chemin.write_bytes(b"pirate")
    with pytest.raises(modeles.ModeleRefuse):
        modeles.obtenir(fichier, tmp_path)
