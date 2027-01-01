"""
Lignes codées : exemples officiels, erreurs de lecture, falsifications.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 16:11
@ Description: Exemples publics de la norme OACI 9303 (pays fictif UTO)

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 16:48
"""
import datetime as dt

import pytest
from hypothesis import given
from hypothesis import strategies as st

from identite.mrz import Format, MrzRefusee, chiffre_de_controle, lire_mrz

JOUR = dt.date(2027, 1, 1)
PASSEPORT = ["P<UTOERIKSSON<<ANNA<MARIA<<<<<<<<<<<<<<<<<<<", "L898902C36UTO7408122F1204159ZE184226B<<<<<10"]
GRANDE = ["I<UTOERIKSSON<<ANNA<MARIA<<<<<<<<<<<", "D231458907UTO7408122F1204159<<<<<<<6"]
CARTE = ["I<UTOD231458907<<<<<<<<<<<<<<<", "7408122F1204159UTO<<<<<<<<<<<6", "ERIKSSON<<ANNA<MARIA<<<<<<<<<<"]
TOUTES = [(PASSEPORT, Format.PASSEPORT, "L898902C3"), (GRANDE, Format.GRANDE_CARTE, "D23145890"), (CARTE, Format.CARTE, "D23145890")]


@pytest.mark.parametrize(("lignes", "forme", "numero"), TOUTES)
def test_exemples_officiels(lignes: list[str], forme: Format, numero: str) -> None:
    """Les trois formats de la norme."""
    piece = lire_mrz(lignes, JOUR)
    assert (piece.format, piece.numero, piece.emetteur, piece.nationalite) == (forme, numero, "UTO", "UTO")
    assert (piece.nom, piece.prenoms, piece.sexe) == ("ERIKSSON", "ANNA MARIA", "F")
    assert (piece.naissance, piece.expiration) == (dt.date(1974, 8, 12), dt.date(2012, 4, 15))
    assert piece.expiree(JOUR) and not piece.expiree(dt.date(2012, 4, 15))


@pytest.mark.parametrize(
    "lignes",
    [
        [ligne.lower().replace("<<", " « ", 1) for ligne in PASSEPORT],
        # Des « < » perdus ou en trop à la lecture
        [PASSEPORT[0][:-9], PASSEPORT[1].replace("<<<<<", "<<<")],
        [PASSEPORT[0] + "<<<", PASSEPORT[1]],
        # O et 0, I et 1, dans une date
        [PASSEPORT[0], PASSEPORT[1].replace("7408122", "74O8I22")],
        [PASSEPORT[0].replace("UTO", "UT0"), PASSEPORT[1]],
        [CARTE[0][:20], CARTE[1].replace("<<<<<<<<<<<", "<<<<<<<"), CARTE[2][:22]],
    ],
)
def test_petites_erreurs_rattrapees(lignes: list[str]) -> None:
    """Rattrapées seulement parce que les chiffres de contrôle le confirment."""
    piece = lire_mrz(lignes, JOUR)
    assert (piece.nom, piece.naissance, piece.emetteur) == ("ERIKSSON", dt.date(1974, 8, 12), "UTO")
    assert piece.numero in {"L898902C3", "D23145890"}


@pytest.mark.parametrize("lignes", [[], [""], ["<"] * 2, ["<" * 44] * 2, ["<" * 30] * 3, PASSEPORT[:1], PASSEPORT[::-1], ["É" * 44] * 2, CARTE[:2], ["A" * 10_000] * 2])
def test_n_importe_quoi_refuse(lignes: list[str]) -> None:
    """Un seul type d'erreur, quel que soit le texte reçu."""
    with pytest.raises(MrzRefusee):
        lire_mrz(lignes, JOUR)


@pytest.mark.parametrize(
    ("lignes", "numero"),
    [
        # Exemples de la norme : la fin du numéro est dans le champ libre
        (["I<UTOD23145890<7349<<<<<<<<<<<", "3407127M9507122UTO<<<<<<<<<<<2", "STEVENSON<<PETER<JOHN<<<<<<<<<"], "D23145890734"),
        (["I<UTOSTEVENSON<<PETER<JOHN<<<<<<<<<<", "D23145890<UTO3407127M95071227349<<<8"], "D23145890734"),
    ],
)
def test_numero_long(lignes: list[str], numero: str) -> None:
    """Le numéro entier est rendu, et sa fin est contrôlée aussi."""
    assert lire_mrz(lignes, JOUR).numero == numero
    with pytest.raises(MrzRefusee):
        lire_mrz([ligne.replace("7349", "7359") for ligne in lignes], JOUR)
    with pytest.raises(MrzRefusee):
        lire_mrz([ligne.replace("7349", "<<<<") for ligne in lignes], JOUR)


@pytest.mark.parametrize(
    ("champ", "nom", "prenoms", "coupe"),
    [
        ("SOSSOU<<AWA", "SOSSOU", "AWA", False),
        ("SOSSOU", "SOSSOU", "", False),
        ("BABA<KOBI<<IBRAHIM<DJALILOU", "BABA KOBI", "IBRAHIM DJALILOU", False),
        ("HOUNKPATIN<AGBODJAN<<MARIE<CLAIRE", "HOUNKPATIN AGBODJAN", "MARIE CLA", True),
        ("ADJOVI<HOUNKPATIN<AGBODJAN<KOUASSI<<MARIE", "ADJOVI HOUNKPATIN AGBODJAN KOU", "", True),
    ],
)
def test_noms(champ: str, nom: str, prenoms: str, coupe: bool) -> None:
    """« < » remplace un espace, « << » sépare nom et prénoms, et un nom trop long est coupé."""
    piece = lire_mrz([*CARTE[:2], champ[:30].ljust(30, "<")], JOUR)
    assert (piece.nom, piece.prenoms, piece.nom_coupe) == (nom, prenoms, coupe)


def test_numero_jamais_corrige() -> None:
    """Un « O » lu à la place d'un zéro : à un humain de regarder."""
    with pytest.raises(MrzRefusee):
        lire_mrz([PASSEPORT[0], PASSEPORT[1].replace("L898902", "L8989O2")], JOUR)


@given(st.sampled_from([t[0] for t in TOUTES]), st.data())
def test_un_chiffre_change_est_vu(lignes: list[str], data: st.DataObject) -> None:
    """Changer un chiffre d'un champ contrôlé est toujours refusé."""
    zones = [(0, 5, 15), (1, 0, 7), (1, 8, 15)] if lignes is CARTE else [(1, 0, 10), (1, 13, 20), (1, 21, 28)]
    rang, debut, fin = data.draw(st.sampled_from(zones))
    places = [i for i in range(debut, fin) if lignes[rang][i].isdigit()]
    place = data.draw(st.sampled_from(places))
    autre = data.draw(st.sampled_from([c for c in "0123456789" if c != lignes[rang][place]]))
    fausses = list(lignes)
    fausses[rang] = lignes[rang][:place] + autre + lignes[rang][place + 1 :]
    with pytest.raises(MrzRefusee):
        lire_mrz(fausses, JOUR)


@given(st.lists(st.text(max_size=60), max_size=4))
def test_texte_quelconque(lignes: list[str]) -> None:
    """Jamais une autre erreur que le refus prévu."""
    with pytest.raises(MrzRefusee):
        lire_mrz(lignes, JOUR)


def test_mauvaise_date_refusee() -> None:
    """Un chiffre de contrôle juste ne rend pas le 31 février possible."""
    bas = f"L898902C36UTO740231{chiffre_de_controle('740231')}F1204159ZE184226B<<<<<1"
    bas += chiffre_de_controle(bas[:10] + bas[13:20] + bas[21:43])
    with pytest.raises(MrzRefusee):
        lire_mrz([PASSEPORT[0], bas], JOUR)
