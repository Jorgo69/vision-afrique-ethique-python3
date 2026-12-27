"""
Décision humaine sur une ligne ou une page (règles M-08 et M-09).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:12
@ Description: Une ligne validée qui existe a forcément été acceptée en connaissance de cause

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:46
"""
import datetime as dt
from dataclasses import dataclass

from cahier.domaine.coherence import Constat, Raison, controler
from cahier.domaine.ligne import Ligne, NomChamp
from cahier.domaine.page import Page, RaisonPage, controler_page

# Sans ces sommes, la dette d'un client serait inventée
SOMMES = frozenset({NomChamp.TOTAL, NomChamp.PAYE, NomChamp.RESTE, NomChamp.MONTANT})
SOMME_INCONNUE = frozenset({Raison.CHAMP_ABSENT, Raison.CHAMP_ILLISIBLE})


class ValidationRefusee(ValueError):
    """La validation ne correspond pas aux constats actuels. Contient ce qui pose problème."""

    def __init__(
        self,
        message: str,
        constats: frozenset[Constat] = frozenset(),
        raisons_page: frozenset[RaisonPage] = frozenset(),
    ) -> None:
        """
        @param message - explication, sans donnée personnelle
        @param constats - constats de ligne en cause
        @param raisons_page - raisons de page en cause
        """
        super().__init__(message)
        self.constats = constats
        self.raisons_page = raisons_page


def a_corriger(constat: Constat) -> bool:
    """
    Dit si un constat exige une correction : l'accepter fausserait les comptes (D-022).

    @param constat - constat à examiner
    @returns True si le commerçant doit saisir une valeur, False s'il peut accepter
    """
    if constat.raison in SOMME_INCONNUE:
        return constat.champ in SOMMES
    return constat.raison in {Raison.PAIEMENT_FAUX, Raison.PAIEMENT_NON_PRECISE}


@dataclass(frozen=True, slots=True)
class Signature:
    """Qui a décidé, et quand."""

    auteur: str
    moment: dt.datetime

    def __post_init__(self) -> None:
        """
        @throws ValueError si l'auteur est vide ou si l'heure n'a pas de fuseau
        """
        if not self.auteur.strip():
            raise ValueError("Une signature doit avoir un auteur")
        # Sans fuseau, l'ordre de deux décisions prises sur deux serveurs serait ambigu
        if self.moment.tzinfo is None:
            raise ValueError("Une signature doit préciser le fuseau horaire")


@dataclass(frozen=True, slots=True)
class LigneValidee:
    """
    Ligne acceptée par une personne.

    Les constats sont recalculés à la création : impossible d'obtenir une ligne
    validée en oubliant un défaut ou en acceptant une ancienne version.
    """

    ligne: Ligne
    # Conservée à côté de la date écrite, pour repérer une vente antidatée (F-04)
    date_envoi: dt.date
    acceptes: frozenset[Constat]
    signature: Signature

    def __post_init__(self) -> None:
        """
        @throws ValidationRefusee si un constat est à corriger, non accepté, ou accepté à tort
        """
        constats = frozenset(controler(self.ligne, self.date_envoi))

        bloquants = frozenset(c for c in constats if a_corriger(c))
        if bloquants:
            raise ValidationRefusee("Des sommes sont à corriger avant de valider", bloquants)
        # Différence dans les deux sens : oubli, ou acceptation d'un défaut qui n'existe plus
        if constats != self.acceptes:
            raise ValidationRefusee("Les constats acceptés ne sont pas ceux de la ligne", constats ^ self.acceptes)


@dataclass(frozen=True, slots=True)
class PageValidee:
    """Page dont toutes les lignes, et le total, ont été acceptés. Tout ou rien."""

    page: Page
    acceptees: frozenset[RaisonPage]
    lignes: tuple[LigneValidee, ...]
    # Calculé par l'appelant, seul à connaître les écritures déjà enregistrées
    deja_saisie: bool = False

    def __post_init__(self) -> None:
        """
        @throws ValidationRefusee si une ligne manque, ou si une raison de la page n'est pas acceptée
        """
        if tuple(validee.ligne for validee in self.lignes) != self.page.lignes:
            raise ValidationRefusee("Les lignes validées ne sont pas celles de la page")
        raisons = controler_page(self.page, self.deja_saisie).raisons
        if raisons != self.acceptees:
            raise ValidationRefusee("La page est à vérifier", raisons_page=raisons ^ self.acceptees)
