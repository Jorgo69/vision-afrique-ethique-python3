"""
Tests des mesures du banc OCR : un instrument faux donnerait une mauvaise décision.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:32
@ Description: Nombres, erreurs de caractères et assemblage des lignes
"""
import pytest
from hypothesis import given
from hypothesis import strategies as st

from bancs.ocr.mesures import Mesure, Mot, assembler, distance, mesurer, nombres


@pytest.mark.parametrize(
    ("texte", "attendu"),
    [
        ("riz 30 000", [30_000]),
        ("riz 30.000 F", [30_000]),
        ("riz 30\u202f000 CFA", [30_000]),
        ("2 x 15 000 = 30 000", [2, 15_000, 30_000]),
        ("1 250 000", [1_250_000]),
        ("2,5 kg", [2.5]),
        ("30000F payé 20000", [30_000, 20_000]),
        ("26/12", [26, 12]),
        ("rien", []),
    ],
)
def test_nombres(texte: str, attendu: list[float]) -> None:
    """Les écritures courantes d'un même montant donnent la même valeur."""
    assert nombres(texte) == attendu


@given(st.integers(min_value=0, max_value=999_999_999))
def test_montant_groupe_ou_non(montant: int) -> None:
    """30000, 30 000 et 30.000 sont le même nombre."""
    groupe = f"{montant:,}"
    assert nombres(str(montant)) == nombres(groupe.replace(",", " ")) == nombres(groupe.replace(",", ".")) == [montant]


@pytest.mark.parametrize(("a", "b", "attendu"), [("", "", 0), ("riz", "riz", 0), ("riz", "", 3), ("riz", "ris", 1), ("huile", "hule", 1)])
def test_distance(a: str, b: str, attendu: int) -> None:
    """Nombre minimal de caractères à changer."""
    assert distance(a, b) == attendu


@given(st.text(max_size=12), st.text(max_size=12))
def test_distance_coherente(a: str, b: str) -> None:
    """Symétrique, nulle seulement entre textes égaux, et bornée par le plus long."""
    assert distance(a, b) == distance(b, a) <= max(len(a), len(b))
    assert (distance(a, b) == 0) == (a == b)


def test_lecture_parfaite() -> None:
    """Majuscules et espaces ne comptent pas comme des erreurs."""
    mesure = mesurer("Awa riz 30 000", "AWA  riz 30000")
    assert (mesure.montants, mesure.montants_lus, mesure.montants_inventes) == (1, 1, 0)


def test_zero_oublie_compte_deux_fois() -> None:
    """Un montant mal lu est à la fois manqué et inventé : c'est l'erreur la plus dangereuse."""
    mesure = mesurer("riz 30 000", "riz 3 000")
    assert (mesure.montants, mesure.montants_lus, mesure.montants_inventes) == (1, 0, 1)


def test_montants_repetes() -> None:
    """Deux ventes au même prix, une seule lue : un sur deux, pas deux sur deux."""
    mesure = mesurer("5000\n5000", "5000")
    assert (mesure.montants, mesure.montants_lus) == (2, 1)


def test_petits_nombres_hors_montants() -> None:
    """Quantités et dates ne gonflent pas le score des montants."""
    assert mesurer("26/12 2 sacs 5000", "5000").montants == 1


def test_total_de_plusieurs_pages() -> None:
    """Les pages s'additionnent : une page courte ne pèse pas autant qu'une page pleine."""
    total = mesurer("1000 2000 3000", "1000 2000 3000") + mesurer("4000", "")
    assert total.taux_montants == 0.75


def test_aucun_montant() -> None:
    """Sans montant attendu, le taux n'existe pas : ni 0 % ni 100 %."""
    assert Mesure().taux_montants is None
    assert Mesure().taux_erreur_caracteres is None


def test_assemblage_des_lignes() -> None:
    """Des mots donnés dans le désordre, sur des lignes un peu penchées, retrouvent leur ordre."""
    mots = [Mot("30000", 200, 14, 20), Mot("huile", 0, 50, 20), Mot("riz", 0, 10, 20), Mot("5000", 200, 56, 20)]
    assert assembler(mots) == "riz 30000\nhuile 5000"
    assert assembler([]) == ""
