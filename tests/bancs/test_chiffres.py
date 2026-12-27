"""
Tests de la correction des lettres prises pour des chiffres.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:49
@ Description: Corrige les montants sans abîmer les mots

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:41
"""
import pytest
from hypothesis import given
from hypothesis import strategies as st

from cahier.lecture.chiffres import corriger_chiffres


@pytest.mark.parametrize(
    ("lu", "attendu"),
    [
        ("reste s00", "reste 500"),
        ("4s oo0", "45 000"),
        ("1s 00o", "15 000"),
        ("huile 4 00o0", "huile 4 0000"),
        ("2 sucre 50o", "2 sucre 500"),
        ("l0 000", "10 000"),
    ],
)
def test_confusions_corrigees(lu: str, attendu: str) -> None:
    """Cas réellement observés pendant l'essai du banc."""
    assert corriger_chiffres(lu) == attendu


@pytest.mark.parametrize("texte", ["riz sucre savon", "Sossou 3 savon", "Koffi 7 huile", "Bio", "2 sols", "sos", "oo", ""])
def test_mots_intacts(texte: str) -> None:
    """Un mot sans aucun chiffre collé n'est jamais touché."""
    assert corriger_chiffres(texte) == texte


@given(st.integers(min_value=0, max_value=99_999_999))
def test_nombre_juste_intact(montant: int) -> None:
    """Un nombre bien lu reste tel quel, et corriger deux fois ne change rien de plus."""
    texte = f"{montant:,}".replace(",", " ")
    assert corriger_chiffres(texte) == texte
    assert corriger_chiffres(corriger_chiffres("s" + texte)) == corriger_chiffres("s" + texte)
