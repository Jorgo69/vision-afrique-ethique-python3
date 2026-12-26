"""
Tests des règles de cohérence (M-02, M-03, M-07, M-10 à M-13).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 14:06
@ Description: Un cas vrai et un cas faux par règle, puis propriétés
"""
from dataclasses import replace
from datetime import date, timedelta
from fractions import Fraction

import pytest
from hypothesis import given
from hypothesis import strategies as st

from cahier.domaine.coherence import AGE_MAXIMAL, Constat, Raison, controler
from cahier.domaine.ligne import Manque, NomChamp, Remboursement, Vente
from cahier.domaine.montant import PLAFOND, Montant
from cahier.domaine.quantite import Quantite
from tests.cahier.strategies import ENVOI, ventes_coherentes, ventes_quelconques

# 2 sacs à 15 000 F, 20 000 F payés, 10 000 F de reste
JUSTE = Vente(
    date=ENVOI,
    client="Awa",
    article="riz",
    quantite=Quantite.unites(2),
    prix=Montant(15_000),
    total=Montant(30_000),
    paye=Montant(20_000),
    reste=Montant(10_000),
)
RENDU = Remboursement(date=ENVOI, client="Awa", montant=Montant(5_000))


def test_lignes_justes() -> None:
    """Une vente et un remboursement complets et justes n'ont aucun constat."""
    assert controler(JUSTE, ENVOI) == ()
    assert controler(RENDU, ENVOI) == ()


def test_quantite_et_prix_facultatifs() -> None:
    """« Riz 30 000 » sans quantité ni prix reste acceptable."""
    ligne = replace(JUSTE, quantite=Manque.ABSENT, prix=Manque.ABSENT)
    assert controler(ligne, ENVOI) == ()


@pytest.mark.parametrize(
    ("ligne", "attendu"),
    [
        (
            replace(JUSTE, total=Montant(3_000), paye=Montant(3_000), reste=Montant(0)),
            Constat(Raison.CALCUL_FAUX, NomChamp.TOTAL),
        ),
        (replace(JUSTE, reste=Montant(9_000)), Constat(Raison.PAIEMENT_FAUX, NomChamp.TOTAL)),
        (
            replace(JUSTE, quantite=Quantite(2_500), prix=Montant(333), total=Montant(832), paye=Montant(832), reste=Montant(0)),
            Constat(Raison.PRODUIT_NON_ENTIER, NomChamp.TOTAL),
        ),
        (
            replace(JUSTE, prix=Montant(PLAFOND)),
            Constat(Raison.PRODUIT_HORS_PLAFOND, NomChamp.TOTAL),
        ),
        (replace(JUSTE, paye=Manque.ABSENT, reste=Manque.ABSENT), Constat(Raison.PAIEMENT_NON_PRECISE, NomChamp.PAYE)),
        (replace(JUSTE, reste=Manque.ABSENT), Constat(Raison.CHAMP_ABSENT, NomChamp.RESTE)),
        (replace(JUSTE, paye=Manque.ABSENT), Constat(Raison.CHAMP_ABSENT, NomChamp.PAYE)),
        (replace(JUSTE, total=Manque.ABSENT), Constat(Raison.CHAMP_ABSENT, NomChamp.TOTAL)),
        (replace(JUSTE, client=Manque.ABSENT), Constat(Raison.CHAMP_ABSENT, NomChamp.CLIENT)),
        (replace(JUSTE, date=Manque.ABSENT), Constat(Raison.CHAMP_ABSENT, NomChamp.DATE)),
        (replace(JUSTE, date=ENVOI + timedelta(days=1)), Constat(Raison.DATE_FUTURE, NomChamp.DATE)),
        (replace(JUSTE, date=ENVOI - AGE_MAXIMAL - timedelta(days=1)), Constat(Raison.DATE_TROP_ANCIENNE, NomChamp.DATE)),
        (replace(RENDU, client=Manque.ABSENT), Constat(Raison.CHAMP_ABSENT, NomChamp.CLIENT)),
        (replace(RENDU, montant=Manque.ABSENT), Constat(Raison.CHAMP_ABSENT, NomChamp.MONTANT)),
        (replace(RENDU, montant=Manque.ILLISIBLE), Constat(Raison.CHAMP_ILLISIBLE, NomChamp.MONTANT)),
        (replace(RENDU, date=ENVOI + timedelta(days=1)), Constat(Raison.DATE_FUTURE, NomChamp.DATE)),
    ],
    ids=lambda v: f"{v.raison.value}-{v.champ.value}" if isinstance(v, Constat) else "",
)
def test_une_seule_raison(ligne: Vente | Remboursement, attendu: Constat) -> None:
    """Chaque défaut isolé donne exactement son constat, et rien d'autre."""
    assert controler(ligne, ENVOI) == (attendu,)


@pytest.mark.parametrize("champ", ["date", "client", "article", "quantite", "prix", "total", "paye", "reste"])
def test_champ_illisible_toujours_signale(champ: str) -> None:
    """Un champ illisible est signalé, même quand il serait facultatif."""
    ligne = Vente(**{**{c: getattr(JUSTE, c) for c in JUSTE.__slots__}, champ: Manque.ILLISIBLE})
    assert Constat(Raison.CHAMP_ILLISIBLE, NomChamp(champ)) in controler(ligne, ENVOI)


def test_paye_superieur_au_total() -> None:
    """Payer plus que le total est signalé, même sans reste écrit."""
    ligne = replace(JUSTE, paye=Montant(40_000), reste=Manque.ABSENT)
    assert Constat(Raison.PAIEMENT_FAUX, NomChamp.TOTAL) in controler(ligne, ENVOI)


def test_client_facultatif_si_tout_est_paye() -> None:
    """Une vente soldée n'a pas besoin du nom du client (M-13)."""
    ligne = replace(JUSTE, client=Manque.ABSENT, paye=Montant(30_000), reste=Montant(0))
    assert controler(ligne, ENVOI) == ()


def test_dette_d_un_franc_exige_un_nom() -> None:
    """La plus petite dette compte déjà (M-13)."""
    ligne = replace(JUSTE, client=Manque.ABSENT, paye=Montant(29_999), reste=Montant(1))
    assert controler(ligne, ENVOI) == (Constat(Raison.CHAMP_ABSENT, NomChamp.CLIENT),)


def test_bornes_de_date() -> None:
    """Le jour de l'envoi et l'âge maximal exact sont acceptés."""
    assert controler(replace(JUSTE, date=ENVOI), ENVOI) == ()
    assert controler(replace(JUSTE, date=ENVOI - AGE_MAXIMAL), ENVOI) == ()


def test_toutes_les_raisons_ensemble() -> None:
    """Plusieurs défauts donnent plusieurs constats, pas seulement le premier."""
    ligne = replace(JUSTE, date=Manque.ABSENT, total=Montant(3_000))
    assert {c.raison for c in controler(ligne, ENVOI)} == {
        Raison.CHAMP_ABSENT,
        Raison.CALCUL_FAUX,
        Raison.PAIEMENT_FAUX,
    }


@given(ventes_coherentes())
def test_vente_construite_juste_est_coherente(vente: Vente) -> None:
    """Aucune fausse alerte sur une vente juste."""
    assert controler(vente, ENVOI) == ()


@given(vente=ventes_coherentes(), ecart=st.integers(min_value=1, max_value=1_000_000))
def test_total_modifie_toujours_repere(vente: Vente, ecart: int) -> None:
    """Changer le total d'une vente juste est toujours repéré (F-03)."""
    assert isinstance(vente.total, Montant)
    fausse = replace(vente, total=vente.total + Montant(ecart))
    assert Raison.CALCUL_FAUX in {c.raison for c in controler(fausse, ENVOI)}


def attendue_coherente(v: Vente, envoi: date) -> bool:
    """Recalcule la cohérence autrement que le code testé, avec des fractions exactes."""
    if Manque.ILLISIBLE in (v.date, v.client, v.article, v.quantite, v.prix, v.total, v.paye, v.reste):
        return False
    if not (isinstance(v.total, Montant) and isinstance(v.paye, Montant) and isinstance(v.reste, Montant)):
        return False
    if not isinstance(v.date, date) or not 0 <= (envoi - v.date).days <= 365:
        return False
    if isinstance(v.quantite, Quantite) and isinstance(v.prix, Montant):
        if Fraction(v.quantite.milliemes, 1000) * v.prix.francs != v.total.francs:
            return False
    if v.paye.francs + v.reste.francs != v.total.francs:
        return False
    return v.reste.francs == 0 or isinstance(v.client, str)


@given(ventes_quelconques() | ventes_coherentes())
def test_coherente_si_et_seulement_si(vente: Vente) -> None:
    """Le verdict est le même que celui du calcul indépendant."""
    assert (controler(vente, ENVOI) == ()) == attendue_coherente(vente, ENVOI)
