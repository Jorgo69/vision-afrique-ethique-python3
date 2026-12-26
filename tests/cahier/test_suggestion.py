"""
Tests des suggestions (règles M-05 et M-12).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 14:06
@ Description: Une suggestion est visible, unique, et ne modifie jamais la ligne
"""
from dataclasses import replace

import pytest
from hypothesis import given

from cahier.domaine.coherence import Raison, controler
from cahier.domaine.ligne import Manque, NomChamp, Vente
from cahier.domaine.montant import Montant
from cahier.domaine.quantite import Quantite
from cahier.domaine.suggestion import Suggestion, prix_exact, quantite_exacte, suggerer
from tests.cahier.strategies import ENVOI, ventes_coherentes, ventes_quelconques
from tests.cahier.test_coherence import JUSTE

F = Montant


def appliquer(vente: Vente, suggestions: tuple[Suggestion, ...]) -> Vente:
    """Imite un commerçant qui accepte tout. Le domaine n'offre pas cette fonction (M-05)."""
    champs = {c: getattr(vente, c) for c in vente.__slots__}
    return Vente(**{**champs, **{s.champ.value: s.valeur for s in suggestions}})


@pytest.mark.parametrize(
    ("ligne", "attendu"),
    [
        # Zéro oublié, confirmé par le paiement
        (replace(JUSTE, total=F(3_000)), {NomChamp.TOTAL: F(30_000)}),
        # Zéro oublié, sans paiement écrit
        (replace(JUSTE, total=F(3_000), paye=Manque.ABSENT, reste=Manque.ABSENT), {NomChamp.TOTAL: F(30_000)}),
        (replace(JUSTE, total=Manque.ILLISIBLE), {NomChamp.TOTAL: F(30_000)}),
        (replace(JUSTE, total=Manque.ABSENT, prix=Manque.ABSENT), {NomChamp.TOTAL: F(30_000)}),
        (replace(JUSTE, reste=Manque.ABSENT), {NomChamp.RESTE: F(10_000)}),
        (replace(JUSTE, paye=Manque.ILLISIBLE), {NomChamp.PAYE: F(20_000)}),
        (replace(JUSTE, prix=Manque.ILLISIBLE), {NomChamp.PRIX: F(15_000)}),
        (replace(JUSTE, quantite=Manque.ILLISIBLE), {NomChamp.QUANTITE: Quantite.unites(2)}),
        # M-12 : rien d'écrit sur le paiement
        (
            replace(JUSTE, paye=Manque.ABSENT, reste=Manque.ABSENT),
            {NomChamp.PAYE: F(30_000), NomChamp.RESTE: F(0)},
        ),
    ],
)
def test_valeur_suggeree(ligne: Vente, attendu: dict[NomChamp, Montant | Quantite]) -> None:
    """Quand une seule valeur est possible, elle est proposée."""
    assert {s.champ: s.valeur for s in suggerer(ligne)} == attendu


@pytest.mark.parametrize(
    "ligne",
    [
        JUSTE,
        # Rabais : le paiement confirme le total écrit, rien à proposer (M-09)
        replace(JUSTE, total=F(28_000), paye=F(28_000), reste=F(0)),
        # Produit et paiement se contredisent : impossible de savoir lequel est faux
        replace(JUSTE, total=Manque.ILLISIBLE, reste=F(9_000)),
        # Payé faux ou reste faux : deux réponses possibles
        replace(JUSTE, reste=F(9_000)),
        # Le total calculé serait inférieur à ce qui est déjà payé
        replace(JUSTE, total=F(3_000), paye=F(40_000), reste=Manque.ABSENT),
        # Payé supérieur au total : le reste serait négatif
        replace(JUSTE, quantite=Manque.ABSENT, paye=F(40_000), reste=Manque.ABSENT),
        # E-007 : déjà payé plus que le total, donc total douteux, donc pas de prix à en tirer
        replace(JUSTE, prix=Manque.ILLISIBLE, total=F(3_000), reste=Manque.ABSENT),
        # Sans produit, l'erreur peut venir du total, du payé ou du reste
        replace(JUSTE, quantite=Manque.ABSENT, reste=F(9_000)),
        # Payé et reste manquent, dont un illisible : il cache peut-être une dette
        replace(JUSTE, paye=Manque.ILLISIBLE, reste=Manque.ABSENT),
        # Prix non entier : 10 000 / 3
        replace(JUSTE, quantite=Quantite.unites(3), prix=Manque.ILLISIBLE, total=F(10_000), paye=F(10_000), reste=F(0)),
        # Produit non entier : aucun total juste à proposer (M-10)
        replace(JUSTE, quantite=Quantite(2_500), prix=F(333), total=Manque.ABSENT),
        # Prix nul : toute quantité conviendrait
        replace(JUSTE, quantite=Manque.ILLISIBLE, prix=F(0), total=F(0), paye=F(0), reste=F(0)),
    ],
)
def test_aucune_suggestion_dans_le_doute(ligne: Vente) -> None:
    """Quand plusieurs réponses sont possibles, le système se tait."""
    assert suggerer(ligne) == ()


def test_quotients_hors_limites() -> None:
    """Un quotient impossible à représenter n'est pas proposé."""
    assert prix_exact(F(999_999_999_999), Quantite(1)) is None
    assert quantite_exacte(F(999_999_999_999), F(1)) is None
    assert quantite_exacte(F(0), F(5)) is None


@given(ventes_quelconques())
def test_suggestion_sans_effet_de_bord(vente: Vente) -> None:
    """La ligne d'origine est intacte, et chaque suggestion change vraiment quelque chose."""
    avant = replace(vente)
    suggestions = suggerer(vente)
    assert vente == avant
    for suggestion in suggestions:
        assert getattr(vente, suggestion.champ.value) != suggestion.valeur


@given(ventes_quelconques())
def test_suggestions_toujours_justes(vente: Vente) -> None:
    """Accepter toutes les suggestions ne crée jamais d'erreur de calcul."""
    suggestions = suggerer(vente)
    if suggestions:
        raisons = {c.raison for c in controler(appliquer(vente, suggestions), ENVOI)}
        assert raisons.isdisjoint({Raison.CALCUL_FAUX, Raison.PAIEMENT_FAUX})


@given(ventes_coherentes())
def test_total_perdu_est_retrouve(vente: Vente) -> None:
    """Le total illisible d'une vente juste est retrouvé exactement."""
    assert suggerer(replace(vente, total=Manque.ILLISIBLE)) == (
        Suggestion(NomChamp.TOTAL, vente.total),  # type: ignore[arg-type]
    )
