"""
Tests du total de page (règle M-04).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:12
@ Description: Somme des ventes comparée au total écrit
"""
from dataclasses import replace

import pytest

from cahier.domaine.ligne import Champ, Manque
from cahier.domaine.montant import PLAFOND, Montant
from cahier.domaine.page import ControlePage, Page, RaisonPage, controler_page
from tests.cahier.test_coherence import JUSTE, RENDU

LIGNES = (JUSTE, JUSTE, RENDU)


@pytest.mark.parametrize(
    ("total", "raisons"),
    [
        (Montant(60_000), frozenset()),
        (Montant(65_000), frozenset({RaisonPage.TOTAL_FAUX})),
        (Manque.ABSENT, frozenset()),
        (Manque.ILLISIBLE, frozenset({RaisonPage.TOTAL_ILLISIBLE})),
    ],
)
def test_total_de_page(total: Champ[Montant], raisons: frozenset[RaisonPage]) -> None:
    """Seules les ventes comptent : le remboursement de 5 000 F n'entre pas dans la somme."""
    assert controler_page(Page(LIGNES, total)) == ControlePage(60_000, raisons)


@pytest.mark.parametrize("manque", list(Manque))
def test_somme_impossible(manque: Manque) -> None:
    """Une vente sans total lisible empêche de vérifier la page, et cela se dit."""
    lignes = (JUSTE, replace(JUSTE, total=manque))
    assert controler_page(Page(lignes, Montant(30_000))) == ControlePage(
        None, frozenset({RaisonPage.SOMME_IMPOSSIBLE})
    )


def test_page_vide_et_somme_enorme() -> None:
    """Une page vide vaut 0, et une somme au-delà du plafond ne fait pas planter le contrôle."""
    assert controler_page(Page(())).somme == 0
    enorme = replace(JUSTE, total=Montant(PLAFOND))
    assert controler_page(Page((enorme, enorme))).somme == 2 * PLAFOND
