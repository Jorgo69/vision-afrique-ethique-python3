"""
Une page complète, de la lecture à la dette de chaque client.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:12
@ Description: Parcours de bout en bout du domaine
"""
from dataclasses import replace

import pytest

from cahier.domaine.coherence import Constat, Raison, controler
from cahier.domaine.journal import Journal
from cahier.domaine.ligne import Manque, NomChamp, Remboursement, Vente
from cahier.domaine.montant import Montant
from cahier.domaine.page import Page, RaisonPage, controler_page
from cahier.domaine.quantite import Quantite
from cahier.domaine.suggestion import Suggestion, suggerer
from cahier.domaine.validation import PageValidee, ValidationRefusee
from tests.cahier.strategies import ENVOI
from tests.cahier.test_coherence import JUSTE
from tests.cahier.test_validation import valider


def test_de_la_page_a_la_dette() -> None:
    """Zéro oublié, rabais et remboursement sur une même page."""
    # Ce que l'OCR aurait lu : Awa avec un zéro oublié, Koffi avec un rabais, Awa qui rembourse
    awa_lue = replace(JUSTE, total=Montant(3_000))
    koffi = Vente(
        date=ENVOI,
        client="Koffi",
        article="huile",
        quantite=Quantite(2_500),
        prix=Montant(1_000),
        total=Montant(2_400),
        paye=Montant(400),
        reste=Montant(2_000),
    )
    rendu = Remboursement(date=ENVOI, client="AWA", montant=Montant(4_000))
    lue = Page((awa_lue, koffi, rendu), Montant(32_400))

    # Le système repère tout, y compris au niveau de la page
    assert controler_page(lue).raisons == {RaisonPage.TOTAL_FAUX}
    assert suggerer(awa_lue) == (Suggestion(NomChamp.TOTAL, Montant(30_000)),)
    with pytest.raises(ValidationRefusee):
        valider(awa_lue, *controler(awa_lue, ENVOI))

    # Le commerçant corrige Awa et accepte le rabais de Koffi : la page tombe juste
    awa = replace(awa_lue, total=Montant(30_000))
    corrigee = replace(lue, lignes=(awa, koffi, rendu))
    rabais = Constat(Raison.CALCUL_FAUX, NomChamp.TOTAL)
    validee = PageValidee(corrigee, frozenset(), (valider(awa), valider(koffi, rabais), valider(rendu)))

    journal = Journal().inscrire_page(validee)
    assert len(journal.ecritures) == 3
    assert journal.dettes() == {"awa": 6_000, "koffi": 2_000}


def test_total_illisible_ne_devient_jamais_zero() -> None:
    """Une page dont un total est illisible ne peut pas entrer dans les comptes."""
    illisible = replace(JUSTE, total=Manque.ILLISIBLE)
    assert controler_page(Page((JUSTE, illisible), Montant(30_000))).somme is None
    with pytest.raises(ValidationRefusee):
        valider(illisible, *controler(illisible, ENVOI))
