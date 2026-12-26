"""
Tests du journal (règle M-06) : ajout seul, corrections et dettes.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:12
@ Description: Exemples, puis suites d'opérations au hasard comparées à un modèle
"""
from dataclasses import replace

import pytest
from hypothesis import settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, precondition, rule

from cahier.domaine.coherence import controler
from cahier.domaine.journal import (
    SANS_NOM,
    Annulation,
    Ecriture,
    Inscription,
    Journal,
    JournalInvalide,
    cle_client,
    effet_sur_dette,
)
from cahier.domaine.ligne import Manque, Remboursement, Vente
from cahier.domaine.montant import Montant
from tests.cahier.strategies import ENVOI
from tests.cahier.test_coherence import JUSTE, RENDU
from tests.cahier.test_validation import SIGNATURE, valider


def test_dette_apres_vente_et_remboursement() -> None:
    """10 000 F dus moins 5 000 F rendus : 5 000 F."""
    journal = Journal().inscrire(valider(JUSTE)).inscrire(valider(RENDU))
    assert journal.dettes() == {"awa": 5_000}


def test_correction_conserve_l_ancienne() -> None:
    """La correction ajoute deux écritures, et le solde suit la nouvelle."""
    avant = Journal().inscrire(valider(JUSTE))
    corrigee = replace(JUSTE, paye=Montant(25_000), reste=Montant(5_000))
    apres = avant.corriger(1, valider(corrigee), "mal lu", SIGNATURE)
    assert apres.ecritures[:1] == avant.ecritures
    assert apres.ecritures[1:] == (
        Annulation(2, 1, "mal lu", SIGNATURE),
        Inscription(3, valider(corrigee), remplace=1),
    )
    assert apres.dettes() == {"awa": 5_000}
    # L'ancien journal n'a pas bougé
    assert avant.dettes() == {"awa": 10_000}


def test_double_correction_refusee() -> None:
    """On corrige la dernière version, jamais une écriture déjà annulée."""
    journal = Journal().inscrire(valider(JUSTE)).corriger(1, valider(JUSTE), "essai", SIGNATURE)
    with pytest.raises(JournalInvalide):
        journal.corriger(1, valider(JUSTE), "encore", SIGNATURE)
    assert journal.corriger(3, valider(JUSTE), "suite", SIGNATURE).dettes() == {"awa": 10_000}


@pytest.mark.parametrize("numero", [0, -1, 2, 99])
def test_annuler_un_numero_inconnu(numero: int) -> None:
    """Un numéro inexistant est refusé, y compris -1 qui viserait la dernière écriture en Python."""
    with pytest.raises(JournalInvalide):
        Journal().inscrire(valider(JUSTE)).annuler(numero, "erreur", SIGNATURE)


def test_annuler_une_annulation_refuse() -> None:
    """Pour revenir en arrière, on réinscrit la ligne : l'historique reste lisible."""
    journal = Journal().inscrire(valider(JUSTE)).annuler(1, "doublon", SIGNATURE)
    assert journal.dettes() == {}
    with pytest.raises(JournalInvalide):
        journal.annuler(2, "regret", SIGNATURE)


def test_motif_obligatoire() -> None:
    """Une annulation sans explication est refusée."""
    with pytest.raises(JournalInvalide):
        Journal().inscrire(valider(JUSTE)).annuler(1, "  ", SIGNATURE)


@pytest.mark.parametrize(
    "ecritures",
    [
        (Inscription(2, valider(JUSTE)),),
        (Inscription(1, valider(JUSTE)), Inscription(1, valider(JUSTE))),
        (Annulation(1, 1, "boucle", SIGNATURE),),
        (Inscription(1, valider(JUSTE), remplace=1),),
        (Inscription(1, valider(JUSTE)), Inscription(2, valider(JUSTE), remplace=1)),
        (
            Inscription(1, valider(JUSTE)),
            Annulation(2, 1, "erreur", SIGNATURE),
            Inscription(3, valider(JUSTE), remplace=1),
            Inscription(4, valider(JUSTE), remplace=1),
        ),
    ],
    ids=["trou", "doublon", "annulation-de-soi", "remplace-soi", "remplace-sans-annuler", "remplace-deux-fois"],
)
def test_journal_falsifie_refuse(ecritures: tuple[Ecriture, ...]) -> None:
    """Un journal reconstruit avec un historique impossible est refusé (F-03)."""
    with pytest.raises(JournalInvalide):
        Journal(ecritures)


def test_noms_regroupes() -> None:
    """Majuscules et espaces ne créent pas deux clientes ; les orthographes différentes, si."""
    assert cle_client("  AWA   Koné ") == cle_client("awa koné")
    assert cle_client("Awa") != cle_client("Hawa")


def test_dette_sans_nom_reste_visible() -> None:
    """Une dette sans nom, acceptée, n'est ni perdue ni attribuée à quelqu'un."""
    journal = Journal()
    for manque in Manque:
        ligne = replace(JUSTE, client=manque)
        journal = journal.inscrire(valider(ligne, *controler(ligne, ENVOI)))
    assert journal.dettes() == {SANS_NOM: 20_000}


def test_avance_visible() -> None:
    """Un client qui rend plus que sa dette a une avance, affichée en négatif."""
    assert Journal().inscrire(valider(RENDU)).dettes() == {"awa": -5_000}


def test_effet_exige_une_somme_connue() -> None:
    """Une somme inconnue ne compte jamais pour zéro."""
    with pytest.raises(JournalInvalide):
        effet_sur_dette(replace(JUSTE, reste=Manque.ILLISIBLE))


class ScenarioJournal(RuleBasedStateMachine):
    """Joue des opérations au hasard et compare le journal à un modèle tenu séparément."""

    def __init__(self) -> None:
        """Départ : journal vide, modèle vide."""
        super().__init__()
        self.journal = Journal()
        self.actives: dict[int, tuple[str, int]] = {}
        self.passe: tuple[Ecriture, ...] = ()

    def ligne(self, client: str, dette: int) -> Vente | Remboursement:
        """Vente à crédit si la dette est positive, remboursement sinon."""
        if dette < 0:
            return Remboursement(date=ENVOI, client=client, montant=Montant(-dette))
        return Vente(date=ENVOI, client=client, total=Montant(dette + 7), paye=Montant(7), reste=Montant(dette))

    @rule(client=st.sampled_from(["awa", "Awa", "koffi"]), dette=st.integers(-50, 50))
    def inscrire(self, client: str, dette: int) -> None:
        """Ajoute une ligne."""
        self.journal = self.journal.inscrire(valider(self.ligne(client, dette)))
        self.actives[len(self.journal.ecritures)] = (client.lower(), dette)

    @precondition(lambda self: self.actives)
    @rule(data=st.data(), client=st.sampled_from(["awa", "koffi"]), dette=st.integers(-50, 50))
    def corriger(self, data: st.DataObject, client: str, dette: int) -> None:
        """Remplace une ligne active, parfois en changeant de client."""
        numero = data.draw(st.sampled_from(sorted(self.actives)))
        self.journal = self.journal.corriger(numero, valider(self.ligne(client, dette)), "erreur", SIGNATURE)
        del self.actives[numero]
        self.actives[len(self.journal.ecritures)] = (client, dette)

    @precondition(lambda self: self.actives)
    @rule(data=st.data())
    def annuler(self, data: st.DataObject) -> None:
        """Annule une ligne active."""
        numero = data.draw(st.sampled_from(sorted(self.actives)))
        self.journal = self.journal.annuler(numero, "doublon", SIGNATURE)
        del self.actives[numero]

    @invariant()
    def historique_intact(self) -> None:
        """Tout ce qui était écrit l'est encore, à l'identique et à la même place."""
        assert self.journal.ecritures[: len(self.passe)] == self.passe
        self.passe = self.journal.ecritures

    @invariant()
    def dettes_exactes(self) -> None:
        """Les dettes sont la somme des lignes actives du modèle."""
        attendu: dict[str, int] = {}
        for client, dette in self.actives.values():
            attendu[client] = attendu.get(client, 0) + dette
        assert self.journal.dettes() == attendu


ScenarioJournal.TestCase.settings = settings(max_examples=150, stateful_step_count=20, deadline=None)
TestScenarioJournal = ScenarioJournal.TestCase
