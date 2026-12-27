"""
Page déjà saisie et noms proches (F-02).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:46
@ Description: Contenu comparé, dates manquantes, ventes répétées
"""
import datetime as dt

import pytest
from hypothesis import given
from hypothesis import strategies as st

from cahier.domaine.doublon import deja_saisie
from cahier.domaine.ligne import Champ, Ligne, Manque, Remboursement, Vente
from cahier.domaine.montant import Montant
from cahier.domaine.noms import nom_proche
from tests.cahier.strategies import ventes_quelconques

LUNDI, MARDI = dt.date(2026, 11, 9), dt.date(2026, 11, 10)
SANS = Manque.ABSENT


def v(client: str, total: int, date: Champ[dt.date] = LUNDI) -> Vente:
    """@returns une vente"""
    return Vente(client=client, total=Montant(total), date=date)


def r(client: str, montant: int, date: Champ[dt.date] = LUNDI) -> Remboursement:
    """@returns un remboursement"""
    return Remboursement(client=client, montant=Montant(montant), date=date)


@pytest.mark.parametrize(("page", "connues", "double"), [
    ([v("Awa", 500), v("Koffi", 700)], [v("AWA ", 500), v("koffi", 700)], True),
    # La moitié des lignes suffit : l'autre moitié a pu être mal lue
    ([v("Awa", 500), v("Koffi", 700), v("Lea", 1), v("Bio", 2)], [v("Awa", 500), v("Koffi", 700)], True),
    ([v("Awa", 500), v("Koffi", 700), v("Lea", 1), v("Bio", 2), v("Zoe", 3)], [v("Awa", 500), v("Koffi", 700)], False),
    # Même vente un autre jour : normal
    ([v("Awa", 500, MARDI), v("Koffi", 700, MARDI)], [v("Awa", 500), v("Koffi", 700)], False),
    # Date non lue d'un côté ou de l'autre
    ([v("Awa", 500, SANS), v("Koffi", 700, SANS)], [v("Awa", 500), v("Koffi", 700)], True),
    ([v("Awa", 500), v("Koffi", 700)], [v("Awa", 500, SANS), v("Koffi", 700, Manque.ILLISIBLE)], True),
    # Une seule ligne : seulement si la date est la même
    ([v("Awa", 500)], [v("Awa", 500)], True),
    ([v("Awa", 500, SANS)], [v("Awa", 500)], False),
    # Une écriture ne sert qu'une fois
    ([v("Awa", 500), v("Awa", 500), v("Awa", 500)], [v("Awa", 500)], False),
    # La date exacte passe avant la date manquante
    ([v("Awa", 500), v("Awa", 500, SANS)], [v("Awa", 500, SANS), v("Awa", 500)], True),
    ([v("Awa", 500)], [r("Awa", 500)], False),
    ([r("Awa", 500)], [r("Awa", 500)], True),
    ([Vente(client="Awa")], [Vente(client="Awa")], False),
    ([], [v("Awa", 500)], False),
])  # fmt: skip
def test_deja_saisie(page: list[Ligne], connues: list[Ligne], double: bool) -> None:
    """Assez de lignes communes, sans gêner un commerçant qui revend la même chose."""
    assert deja_saisie(page, connues) is double


@given(st.lists(ventes_quelconques(), min_size=2, max_size=6), st.lists(ventes_quelconques(), max_size=4))
def test_page_identique_toujours_reperee(page: list[Vente], autres: list[Vente]) -> None:
    """La même page, au milieu d'autres ventes et dans un autre ordre, est repérée si deux sommes sont lues."""
    lues = [ligne for ligne in page if isinstance(ligne.total, Montant)]
    if len(lues) >= 2:
        assert deja_saisie(page, [*autres, *reversed(page)])


@pytest.mark.parametrize(("nom", "connus", "propose"), [
    ("Kofi", ["Koffi", "Awa"], "Koffi"), ("Sosou", ["Sossou"], "Sossou"), ("Cossou", ["Sossou"], "Sossou"),
    ("Rachidaa", ["Rachida"], "Rachida"), ("koffi", ["Koffi"], None), ("Kofi", ["Kofi", "Koffi"], None),
    # Deux clients possibles : ne pas choisir
    ("Kofi", ["Koffi", "Kofa"], None), ("Kofi", ["Koffi", "KOFFI"], "KOFFI"),
    ("Awa", ["Hawa"], None), ("Hawa", ["Awa"], None), ("Kofi", ["Kossi"], None), ("Kofi", [], None),
])  # fmt: skip
def test_nom_proche(nom: str, connus: list[str], propose: str | None) -> None:
    """Une seule lettre d'écart et un seul candidat."""
    assert nom_proche(nom, connus) == propose


@given(st.text("abc", min_size=4, max_size=7), st.data())
def test_une_lettre_exactement(nom: str, data: st.DataObject) -> None:
    """Toute lettre ajoutée, retirée ou remplacée se retrouve, dans les deux sens."""
    i = data.draw(st.integers(0, len(nom) - 1))
    for autre in (nom[:i] + "z" + nom[i:], nom[:i] + "z" + nom[i + 1 :]):
        assert nom_proche(autre, [nom]) == nom
        assert nom_proche(nom, [autre]) == autre
