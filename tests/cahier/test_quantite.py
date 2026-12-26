"""
Tests des quantités exactes (règle M-10).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 14:00
@ Description: Construction et produit quantité par prix, sans arrondi
"""
from fractions import Fraction
from typing import cast

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from cahier.domaine.montant import PLAFOND, Montant
from cahier.domaine.quantite import (
    PLAFOND_MILLIEMES,
    ProduitImpossible,
    Quantite,
    QuantiteInvalide,
    RaisonProduit,
    prix_total,
)


@pytest.mark.parametrize("valeur", [2.5, True, "2", None, 0, -1, PLAFOND_MILLIEMES + 1])
def test_quantite_refusee(valeur: object) -> None:
    """Virgule flottante, booléen, texte, zéro, négatif et excès sont refusés."""
    with pytest.raises(QuantiteInvalide):
        Quantite(cast(int, valeur))


def test_unites() -> None:
    """Trois sacs valent 3000 millièmes."""
    assert Quantite.unites(3) == Quantite(3000)


def test_unites_refuse_la_virgule() -> None:
    """2.5 unités passe par les millièmes, jamais par un nombre à virgule."""
    with pytest.raises(QuantiteInvalide):
        Quantite.unites(cast(int, 2.5))


def test_demi_kilo_exact() -> None:
    """2,5 kg à 1000 F font 2500 F."""
    assert prix_total(Quantite(2500), Montant(1000)) == Montant(2500)


def test_produit_non_entier_signale() -> None:
    """2,5 kg à 333 F font 832,5 F : signalé, avec la valeur exacte, sans arrondi."""
    assert prix_total(Quantite(2500), Montant(333)) == ProduitImpossible(
        RaisonProduit.NON_ENTIER, 832_500
    )


def test_produit_hors_plafond_signale() -> None:
    """Un produit démesuré est un résultat à montrer, pas une panne."""
    resultat = prix_total(Quantite.unites(2), Montant(PLAFOND))
    assert resultat == ProduitImpossible(RaisonProduit.HORS_PLAFOND, 2 * PLAFOND * 1000)


@given(
    milliemes=st.integers(min_value=1, max_value=PLAFOND_MILLIEMES),
    francs=st.integers(min_value=0, max_value=PLAFOND),
)
@example(milliemes=1000, francs=PLAFOND)
@example(milliemes=1001, francs=PLAFOND)
def test_produit_toujours_exact(milliemes: int, francs: int) -> None:
    """Comparé à un calcul en fractions exactes, le produit est juste ou signalé."""
    exact = Fraction(milliemes, 1000) * francs
    resultat = prix_total(Quantite(milliemes), Montant(francs))
    if isinstance(resultat, Montant):
        assert resultat.francs == exact
    else:
        assert Fraction(resultat.milliemes_de_franc, 1000) == exact
        assert exact > PLAFOND or exact.denominator != 1
