"""
Aller-retour d'une écriture vers JSON, sans perte (T-05).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:12
@ Description: Toutes les lignes possibles, textes piégés, contenus abîmés
"""
import datetime as dt
import json

import pytest
from hypothesis import given
from hypothesis import strategies as st

from cahier.domaine.coherence import controler
from cahier.domaine.journal import Annulation, Inscription
from cahier.domaine.ligne import Ligne, Manque, Remboursement, Vente
from cahier.domaine.montant import PLAFOND, Montant
from cahier.domaine.quantite import PLAFOND_MILLIEMES, Quantite
from cahier.domaine.validation import LigneValidee, Signature, a_corriger
from cahier.stockage.conversion import (
    ContenuIllisible,
    depuis_texte,
    en_texte,
    ligne_depuis_json,
    ligne_en_json,
)
from tests.cahier.strategies import ENVOI, manques

# N'importe quel texte non vide : accents, guillemets, retours à la ligne, écritures non latines
textes = st.text(min_size=1, max_size=30).filter(str.strip)
montants = st.integers(0, PLAFOND).map(Montant)
quantites = st.integers(1, PLAFOND_MILLIEMES).map(Quantite)
dates = st.dates()
heures = st.datetimes(timezones=st.sampled_from([dt.UTC, dt.timezone(dt.timedelta(hours=1))]))
signatures = st.builds(Signature, textes, heures)
lignes: st.SearchStrategy[Ligne] = st.builds(
    Vente,
    date=dates | manques,
    client=textes | manques,
    article=textes | manques,
    quantite=quantites | manques,
    prix=montants | manques,
    total=montants | manques,
    paye=montants | manques,
    reste=montants | manques,
) | st.builds(Remboursement, date=dates | manques, client=textes | manques, montant=montants | manques)


@given(lignes)
def test_toute_ligne_revient_identique(ligne: Ligne) -> None:
    """Rien n'est perdu ni changé, même dans une ligne pleine de défauts."""
    assert ligne_depuis_json(json.loads(json.dumps(ligne_en_json(ligne)))) == ligne


@given(lignes, signatures, st.none() | st.integers(1, 9))
def test_toute_inscription_revient_identique(ligne: Ligne, signature: Signature, remplace: int | None) -> None:
    """Constats acceptés, signature et numéro remplacé compris."""
    constats = frozenset(controler(ligne, ENVOI))
    if any(a_corriger(c) for c in constats):
        return
    ecriture = Inscription(10, LigneValidee(ligne, ENVOI, constats, signature), remplace)
    texte = en_texte(ecriture)
    assert depuis_texte(10, texte) == ecriture
    # Même écriture, même texte : son empreinte en dépend
    assert en_texte(depuis_texte(10, texte)) == texte


@given(st.integers(1, 9), textes, signatures)
def test_toute_annulation_revient_identique(cible: int, motif: str, signature: Signature) -> None:
    """Motif et signature compris."""
    ecriture = Annulation(10, cible, motif, signature)
    assert depuis_texte(10, en_texte(ecriture)) == ecriture


def test_absent_illisible_et_zero_restent_distincts() -> None:
    """Les trois donnent trois textes différents."""
    ecrits = [ligne_en_json(Remboursement(montant=m))["montant"] for m in (*Manque, Montant(0))]
    assert ecrits == [{"manque": "absent"}, {"manque": "illisible"}, 0]


BON = en_texte(
    Inscription(
        1,
        LigneValidee(
            Remboursement(date=ENVOI, client="Awa", montant=Montant(5000)),
            ENVOI,
            frozenset(),
            Signature("test", dt.datetime(2026, 12, 26, tzinfo=dt.UTC)),
        ),
    )
)


def test_constats_ecrits_dans_un_ordre_fixe() -> None:
    """L'ordre d'un ensemble change d'un lancement à l'autre : il ne doit pas changer l'empreinte."""
    vente = Vente(client=Manque.ILLISIBLE, article=Manque.ILLISIBLE, prix=Manque.ILLISIBLE, quantite=Manque.ILLISIBLE,
                  total=Montant(5), paye=Montant(5), reste=Montant(0))
    constats = frozenset(controler(vente, ENVOI))
    signature = Signature("test", dt.datetime(2026, 12, 26, tzinfo=dt.UTC))
    ecrits = json.loads(en_texte(Inscription(1, LigneValidee(vente, ENVOI, constats, signature))))["acceptes"]
    assert len(ecrits) == 5
    assert ecrits == sorted(ecrits)


def test_cible_booleenne_refusee() -> None:
    """true vaut 1 pour Python : il désignerait la première écriture."""
    texte = en_texte(Annulation(2, 1, "x", Signature("test", dt.datetime(2026, 12, 26, tzinfo=dt.UTC))))
    with pytest.raises(ContenuIllisible):
        depuis_texte(2, texte.replace('"cible":1', '"cible":true'))


@pytest.mark.parametrize(
    ("avant", "apres"),
    [
        ('"v":1', '"v":2'),
        ('"v":1', '"x":1'),
        ("5000", "true"),
        ("5000", "5000.0"),
        ("5000", '"5000"'),
        ("5000", "-1"),
        ('"montant":5000', '"montant":{"manque":"inconnu"}'),
        ('"type":"remboursement"', '"type":"don"'),
        ('"type":"inscription"', '"type":"autre"'),
        ('"acceptes":[]', '"acceptes":[["calcul_faux","total"]]'),
        ('"acceptes":[]', '"acceptes":[["calcul_faux"]]'),
        ('"acceptes":[]', '"acceptes":"non"'),
        ('"Awa"', '" "'),
        ("+00:00", ""),
        ("}", ""),
    ],
)
def test_contenu_abime_refuse(avant: str, apres: str) -> None:
    """Un contenu abîmé est refusé, jamais interprété au mieux."""
    assert depuis_texte(1, BON)
    assert avant in BON
    with pytest.raises(ContenuIllisible):
        depuis_texte(1, BON.replace(avant, apres))


def test_ligne_saisie_garde_sa_forme() -> None:
    """Le nouveau champ n'apparaît que s'il sert : les empreintes des anciennes écritures restent justes."""
    ligne = Vente(total=Montant(500))
    assert "a_confirmer" not in ligne_en_json(ligne)
    assert ligne_depuis_json(ligne_en_json(ligne)) == ligne
