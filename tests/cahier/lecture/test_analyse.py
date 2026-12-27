"""
Du texte lu aux lignes du cahier (T-04 phase 1).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:41
@ Description: Exemples, pages artificielles, et aucun chiffre perdu sur du texte quelconque
"""
import datetime as dt

import pytest
from hypothesis import given
from hypothesis import strategies as st

from cahier.domaine.coherence import Raison, controler
from cahier.domaine.ligne import Ligne, LigneInvalide, Manque, NomChamp, Remboursement, Vente
from cahier.domaine.montant import Montant
from cahier.domaine.quantite import Quantite
from cahier.domaine.validation import LigneValidee, Signature, ValidationRefusee, a_corriger
from cahier.lecture.analyse import Lecture, analyser

JOUR = dt.date(2026, 12, 27)
F = Montant
SOMMES = {NomChamp.PRIX, NomChamp.TOTAL, NomChamp.PAYE, NomChamp.RESTE, NomChamp.MONTANT}


def lire(texte: str) -> Lecture:
    """Analyse un texte écrit sur plusieurs lignes."""
    return analyser(texte.split("\n"), JOUR)


def seule(texte: str) -> dict[str, object]:
    """@returns les champs écrits de la seule ligne attendue, en clair"""
    (ligne,) = lire(texte).page.lignes
    champs: dict[str, object] = {"type": type(ligne).__name__}
    for nom in NomChamp:
        valeur = getattr(ligne, nom.value, Manque.ABSENT)
        if valeur is Manque.ABSENT:
            continue
        match valeur:
            case Montant():
                champs[nom.value] = valeur.francs
            case Quantite():
                champs[nom.value] = valeur.milliemes / 1000
            case Manque.ILLISIBLE:
                champs[nom.value] = "?"
            case _:
                champs[nom.value] = valeur
    return champs


@pytest.mark.parametrize(("texte", "attendu"), [
    ("Awa 3 savon 45 000 reste 15 000", {"client": "Awa", "article": "savon", "quantite": 3, "total": 45000, "reste": 15000}),
    ("Mama Bio 5 maïs 112.500", {"client": "Mama Bio", "article": "maïs", "quantite": 5, "total": 112500}),
    ("Awa 2 riz à 15 000 30 000", {"client": "Awa", "article": "riz", "quantite": 2, "prix": 15000, "total": 30000}),
    ("Awa 2 riz 15 000 30 000", {"client": "Awa", "article": "riz", "quantite": 2, "prix": 15000, "total": 30000}),
    ("riz 2x15000 = 30000 payé 20 000 reste 10 000",
     {"article": "riz", "quantite": 2, "prix": 15000, "total": 30000, "paye": 20000, "reste": 10000}),
    ("Rachida 2,5 kg riz 1 250 FCFA", {"client": "Rachida", "article": "kg riz", "quantite": 2.5, "total": 1250}),
    ("Awa 1l huile 1200f", {"client": "Awa", "article": "litre huile", "quantite": 1, "total": 1200}),
    ("riz 30 000", {"article": "riz", "total": 30000}),
    ("riz 2 30 000", {"article": "riz", "quantite": 2, "total": 30000}),
    ("Awa 1 pain 500 payé", {"client": "Awa", "article": "pain", "quantite": 1, "total": 500}),
    ("Awa 1 pain 500 reste 0", {"client": "Awa", "article": "pain", "quantite": 1, "total": 500, "reste": 0}),
    # Lettres prises pour des chiffres
    ("Sossou 3 savon 4s oo0 reste 1s 00o", {"client": "Sossou", "article": "savon", "quantite": 3, "total": 45000, "reste": 15000}),
])  # fmt: skip
def test_ventes(texte: str, attendu: dict[str, object]) -> None:
    """Façons courantes d'écrire une vente."""
    assert seule(texte) == {"type": "Vente"} | attendu


@pytest.mark.parametrize("texte", ["Awa a payé 5 000", "Awa paye 5000 F", "Awa a pay 5 000", "Awa versé 5.000", "Awa avance 5 000", "Awa a remboursé 5 000"])
def test_remboursements(texte: str) -> None:
    """Un nom, un paiement et une somme : ce n'est pas une vente (M-11)."""
    assert seule(texte) == {"type": "Remboursement", "client": "Awa", "montant": 5000}


@pytest.mark.parametrize(("texte", "champ"), [
    ("Sossou 3 savon 2% soo", "total"), ("Awa 9 sucre 20z 500", "total"), ("Awa 2 riz 022 500", "total"),
    ("Awa 1 pain 200 s", "total"), ("Awa 2 riz 3 000 restc 500", "reste"), ("Awa 2 riz 3 000 reste", "reste"),
    ("Awa 2 riz 3 000 reste 5 00", "reste"), ("Awa 2 riz", "total"), ("Awa 2 riz 12,5", "total"), ("Awa a payé 5z", "montant"),
    ("Awa 2 riz 3 000 reste 500 reste 200", "reste"), ("Awa 2 riz 1 000 2 000 3 000", "reste"),
    ("Awa 2 riz 9 999 999 999 999 999", "total"), ("Awa 0 riz 500", "quantite"), ("Awa 2 riz 3 000 reste 500 1200", "reste"), ("Awa 2 riz 3 000 reste 15 0", "reste"),
    ("Awa 2 riz 3 000 reste payé 500", "reste"), ("Awa 2 riz 3 000 reste encore 500", "reste"),
])  # fmt: skip
def test_incompris_donc_illisible(texte: str, champ: str) -> None:
    """Un nombre abîmé ou de trop n'est jamais deviné."""
    assert seule(texte)[champ] == "?"


def test_pas_de_debiteur_invente() -> None:
    """« Awa savon » mélange peut-être un nom et un article : la dette n'est attribuée à personne."""
    (ligne,) = lire("Awa savon 1 500 reste 500").page.lignes
    assert ligne.client is Manque.ABSENT
    assert Raison.CHAMP_ABSENT in {c.raison for c in controler(ligne, JOUR) if c.champ is NomChamp.CLIENT}


@pytest.mark.parametrize(("texte", "date"), [
    ("27/12", JOUR), ("Lundi 26/12/2026", dt.date(2026, 12, 26)), ("le 1er mars", dt.date(2026, 3, 1)),
    ("Date : 05-11-26", dt.date(2026, 11, 5)), ("3 déc. 2025", dt.date(2025, 12, 3)), ("28/12", dt.date(2025, 12, 28)),
    ("2 Août", dt.date(2026, 8, 2)), ("31/02", Manque.ILLISIBLE), ("12/13/2026", Manque.ILLISIBLE),
])  # fmt: skip
def test_dates(texte: str, date: dt.date | Manque) -> None:
    """Une date seule vaut pour les lignes suivantes. Sans année, la plus proche dans le passé."""
    page = lire(f"Awa 1 riz 500\n{texte}\nAwa 1 riz 500\nKoffi 1 riz 500").page
    assert [ligne.date for ligne in page.lignes] == [Manque.ABSENT, date, date]


def test_quantite_n_est_pas_une_date() -> None:
    """« 2.5 kg » en début de ligne reste une quantité."""
    assert seule("2.5 kg riz 1 250")["quantite"] == 2.5
    assert lire("26/12 Awa 1 riz 500").page.lignes[0].date == dt.date(2026, 12, 26)


@pytest.mark.parametrize(("texte", "total"), [
    ("Total 45 000", F(45000)), ("TOTAL du jour : 45.000 F", F(45000)), ("Total", Manque.ILLISIBLE),
    ("Total 4z 000", Manque.ILLISIBLE), ("Total 500\nTotal 700", Manque.ILLISIBLE), ("Awa 1 riz 500", Manque.ABSENT),
])  # fmt: skip
def test_total_de_page(texte: str, total: Montant | Manque) -> None:
    """Un seul total, ou il est illisible."""
    assert lire(texte).page.total == total


def test_texte_garde_et_taches_ignorees() -> None:
    """Le texte lu reste à côté, sauf les traits et les taches."""
    lecture = lire(" t e\n--\n\n Awa 1 riz 500 \nCahier de Mama")
    assert lecture.texte == ("Awa 1 riz 500", "Cahier de Mama")
    # Une ligne sans chiffre est montrée quand même : c'est peut-être une vente mal lue
    assert len(lecture.page.lignes) == 2


def test_rien_ne_se_valide_sans_confirmer() -> None:
    """Chaque somme lue demande un accord, même quand la ligne est juste (M-14)."""
    (ligne,) = lire("27/12 Awa 2 riz x 15 000 = 30 000 payé 20 000 reste 10 000").page.lignes
    signature = Signature("Awa", dt.datetime(2026, 12, 27, 12, tzinfo=dt.UTC))
    constats = frozenset(controler(ligne, JOUR))
    assert {(c.raison, c.champ) for c in constats} == {
        (Raison.LECTURE_A_CONFIRMER, champ)
        for champ in (NomChamp.CLIENT, NomChamp.PRIX, NomChamp.TOTAL, NomChamp.PAYE, NomChamp.RESTE)
    }
    assert not any(a_corriger(c) for c in constats)
    with pytest.raises(ValidationRefusee):
        LigneValidee(ligne, JOUR, frozenset(), signature)
    assert LigneValidee(ligne, JOUR, constats, signature).acceptes == constats


def test_plus_que_les_sommes_a_confirmer() -> None:
    """Le nom qui porte la dette, et une quantité où des lettres ont été changées en chiffres."""
    rendu, corrigee = lire("Awa a payé 5 000\nKoffi l2 savon 500").page.lignes
    assert rendu.a_confirmer == {NomChamp.CLIENT, NomChamp.MONTANT}
    assert corrigee.a_confirmer == {NomChamp.QUANTITE, NomChamp.TOTAL}


@pytest.mark.parametrize("construire", [
    lambda: Vente(a_confirmer=frozenset({NomChamp.TOTAL})),
    lambda: Vente(total=Manque.ILLISIBLE, a_confirmer=frozenset({NomChamp.TOTAL})),
    lambda: Remboursement(client="Awa", a_confirmer=frozenset({NomChamp.PRIX})),
])  # fmt: skip
def test_confirmer_une_valeur_absente(construire: object) -> None:
    """Rien à confirmer là où rien n'est lu."""
    with pytest.raises(LigneInvalide):
        construire()  # type: ignore[operator]


def sommes(ligne: Ligne) -> set[NomChamp]:
    """@returns les sommes qui ont une valeur"""
    return {nom for nom in SOMMES if isinstance(getattr(ligne, nom.value, None), Montant)}


morceaux = st.one_of(
    st.sampled_from(["Awa", "riz", "a", "x", "=", "reste", "payé", "total", "F", "s", "27/12", "3", "0", "15 000", "2,5", "4s", "oo0", "20z", "%"]),
    st.text(max_size=6),
)


@given(st.lists(st.lists(morceaux, max_size=8).map(" ".join), max_size=5))
def test_aucun_chiffre_ne_disparait(lignes: list[str]) -> None:
    """Texte quelconque : jamais de panne, sommes toujours à confirmer, et tout chiffre laisse une trace."""
    lecture = analyser(lignes, JOUR)
    page = lecture.page
    for ligne in page.lignes:
        assert sommes(ligne) <= ligne.a_confirmer
    for texte in lignes:
        if any(c.isdigit() for c in texte):
            assert texte.strip() in lecture.texte
            seul = analyser([texte, "Awa 1 riz 500"], JOUR).page
            # Une ligne, un total, ou une date reportée sur la suite
            assert len(seul.lignes) == 2 or seul.total is not Manque.ABSENT or seul.lignes[0].date is not Manque.ABSENT


@given(
    st.sampled_from(["Awa", "Mama Bio", "Rachida"]), st.integers(1, 99), st.sampled_from(["savon", "maïs", "sac de riz"]),
    st.integers(100, 9_999_999), st.none() | st.integers(1, 999_999), st.sampled_from([" ", ".", ""]),
)  # fmt: skip
def test_aller_retour(client: str, quantite: int, article: str, total: int, reste: int | None, separateur: str) -> None:
    """Une ligne bien écrite redonne exactement ses valeurs."""

    def ecrit(somme: int) -> str:
        """@returns la somme avec ses milliers séparés"""
        return f"{somme:,}".replace(",", separateur)

    texte = f"{client} {quantite} {article} {ecrit(total)}" + (f" reste {ecrit(reste)}" if reste else "")
    attendu: dict[str, object] = {"type": "Vente", "client": client, "article": article, "quantite": quantite, "total": total}
    assert seule(texte) == attendu | ({"reste": reste} if reste else {})
