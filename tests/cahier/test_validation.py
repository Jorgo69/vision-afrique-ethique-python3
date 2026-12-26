"""
Tests de la validation humaine (règles M-08 et M-09).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:12
@ Description: Rien n'est validé sans acceptation explicite
"""
from dataclasses import replace
from datetime import UTC, datetime

import pytest
from hypothesis import given

from cahier.domaine.coherence import Constat, Raison, controler
from cahier.domaine.ligne import Ligne, Manque, NomChamp, Vente
from cahier.domaine.montant import Montant
from cahier.domaine.page import Page, RaisonPage
from cahier.domaine.validation import (
    LigneValidee,
    PageValidee,
    Signature,
    ValidationRefusee,
    a_corriger,
)
from tests.cahier.strategies import ENVOI, ventes_quelconques
from tests.cahier.test_coherence import JUSTE, RENDU

SIGNATURE = Signature("Ibra", datetime(2026, 12, 26, 18, 0, tzinfo=UTC))
RABAIS = replace(JUSTE, total=Montant(28_000), paye=Montant(28_000), reste=Montant(0))
CALCUL_FAUX = Constat(Raison.CALCUL_FAUX, NomChamp.TOTAL)


def valider(ligne: Ligne, *acceptes: Constat) -> LigneValidee:
    """Valide une ligne avec les constats acceptés."""
    return LigneValidee(ligne, ENVOI, frozenset(acceptes), SIGNATURE)


def test_ligne_juste_validee() -> None:
    """Une ligne sans constat se valide directement."""
    assert valider(JUSTE).ligne == JUSTE


def test_rabais_refuse_puis_accepte() -> None:
    """Un rabais doit être accepté, et l'acceptation est conservée (M-09)."""
    with pytest.raises(ValidationRefusee) as refus:
        valider(RABAIS)
    assert refus.value.constats == {CALCUL_FAUX}
    assert valider(RABAIS, CALCUL_FAUX).acceptes == {CALCUL_FAUX}


def test_acceptation_perimee_refusee() -> None:
    """Accepter un défaut qui n'existe pas trahit une ligne modifiée entre-temps."""
    with pytest.raises(ValidationRefusee):
        valider(JUSTE, CALCUL_FAUX)


@pytest.mark.parametrize(
    "ligne",
    [
        replace(JUSTE, total=Manque.ABSENT),
        replace(JUSTE, total=Manque.ILLISIBLE),
        replace(JUSTE, reste=Manque.ILLISIBLE),
        replace(JUSTE, paye=Manque.ABSENT),
        replace(JUSTE, paye=Manque.ABSENT, reste=Manque.ABSENT),
        replace(JUSTE, reste=Montant(9_000)),
        replace(RENDU, montant=Manque.ILLISIBLE),
    ],
)
def test_argent_inconnu_jamais_acceptable(ligne: Ligne) -> None:
    """Même en acceptant tout, une somme inconnue ou contradictoire doit être corrigée."""
    with pytest.raises(ValidationRefusee):
        valider(ligne, *controler(ligne, ENVOI))


@pytest.mark.parametrize(
    "ligne",
    [replace(JUSTE, client=Manque.ABSENT), replace(JUSTE, date=Manque.ILLISIBLE), replace(JUSTE, article=Manque.ILLISIBLE)],
)
def test_information_secondaire_acceptable(ligne: Ligne) -> None:
    """Nom, date ou article manquants sont acceptables par le commerçant."""
    assert valider(ligne, *controler(ligne, ENVOI)).ligne == ligne


@given(ventes_quelconques())
def test_vente_validee_a_toujours_des_comptes_justes(vente: Vente) -> None:
    """Quoi que le commerçant accepte, une vente validée vérifie payé + reste = total."""
    constats = controler(vente, ENVOI)
    if any(a_corriger(c) for c in constats):
        with pytest.raises(ValidationRefusee):
            valider(vente, *constats)
        return
    validee = valider(vente, *constats).ligne
    assert isinstance(validee, Vente)
    assert isinstance(validee.total, Montant)
    assert isinstance(validee.paye, Montant)
    assert isinstance(validee.reste, Montant)
    assert validee.paye + validee.reste == validee.total


@pytest.mark.parametrize(("auteur", "moment"), [("  ", SIGNATURE.moment), ("Ibra", datetime(2026, 12, 26, 18, 0))])
def test_signature_incomplete_refusee(auteur: str, moment: datetime) -> None:
    """Il faut savoir qui a validé, et à quelle heure sans ambiguïté de fuseau."""
    with pytest.raises(ValueError, match="signature"):
        Signature(auteur, moment)


def test_page_validee() -> None:
    """Une page juste se valide avec toutes ses lignes."""
    page = Page((JUSTE, RENDU), Montant(30_000))
    assert PageValidee(page, frozenset(), (valider(JUSTE), valider(RENDU))).page == page


def test_page_au_total_faux() -> None:
    """Le total de page faux doit être accepté lui aussi."""
    page = Page((JUSTE,), Montant(31_000))
    with pytest.raises(ValidationRefusee) as refus:
        PageValidee(page, frozenset(), (valider(JUSTE),))
    assert refus.value.raisons_page == {RaisonPage.TOTAL_FAUX}
    assert PageValidee(page, frozenset({RaisonPage.TOTAL_FAUX}), (valider(JUSTE),)).acceptees


def test_page_incomplete_refusee() -> None:
    """Oublier ou remplacer une ligne de la page est refusé."""
    page = Page((JUSTE, RENDU))
    for lignes in ((valider(JUSTE),), (valider(RENDU), valider(JUSTE))):
        with pytest.raises(ValidationRefusee):
            PageValidee(page, frozenset(), lignes)
