"""
Tests des montants en francs CFA (règle M-01).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 14:00
@ Description: Construction, addition et écart, par exemples et par propriétés
"""
from typing import cast

import pytest
from hypothesis import given
from hypothesis import strategies as st

from cahier.domaine.montant import PLAFOND, Montant, MontantInvalide

francs = st.integers(min_value=0, max_value=PLAFOND)


@pytest.mark.parametrize("valeur", [0, 1, 30_000, PLAFOND])
def test_montant_valide(valeur: int) -> None:
    """Les bornes et un montant courant sont acceptés tels quels."""
    assert Montant(valeur).francs == valeur


@pytest.mark.parametrize("valeur", [10.5, 10.0, True, "100", None])
def test_type_refuse(valeur: object) -> None:
    """Virgule, booléen et texte sont refusés, même si Python saurait calculer avec."""
    with pytest.raises(MontantInvalide):
        Montant(cast(int, valeur))


@pytest.mark.parametrize("valeur", [-1, PLAFOND + 1])
def test_hors_bornes_refuse(valeur: int) -> None:
    """Un montant négatif ou au-delà du plafond ne peut pas exister."""
    with pytest.raises(MontantInvalide):
        Montant(valeur)


def test_non_modifiable() -> None:
    """Un montant créé ne change plus."""
    montant = Montant(100)
    with pytest.raises(AttributeError):
        montant.francs = 200  # type: ignore[misc]
    assert montant.francs == 100


def test_somme_au_dela_du_plafond_refusee() -> None:
    """Une somme trop grande est refusée, pas tronquée."""
    with pytest.raises(MontantInvalide):
        Montant(PLAFOND) + Montant(1)


@given(a=francs, b=francs)
def test_addition_exacte(a: int, b: int) -> None:
    """L'addition donne le total exact, ou un refus au-delà du plafond."""
    if a + b > PLAFOND:
        with pytest.raises(MontantInvalide):
            Montant(a) + Montant(b)
    else:
        assert (Montant(a) + Montant(b)).francs == a + b


@given(a=francs, b=francs)
def test_ecart_signe(a: int, b: int) -> None:
    """L'écart est exact, signé, et nul seulement pour deux montants égaux."""
    ecart = Montant(a).ecart(Montant(b))
    assert ecart == a - b
    assert (ecart == 0) == (Montant(a) == Montant(b))
