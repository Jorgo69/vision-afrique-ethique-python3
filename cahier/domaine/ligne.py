"""
Lignes d'un cahier telles qu'elles ont été lues : ventes et remboursements (règle M-11).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 14:08
@ Description: Types Vente et Remboursement, champs absents ou illisibles

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:41
"""
import datetime as dt
from dataclasses import dataclass
from enum import Enum

from cahier.domaine.montant import Montant
from cahier.domaine.quantite import Quantite


class Manque(Enum):
    """Pourquoi un champ n'a pas de valeur. Ne jamais remplacer par zéro."""

    ABSENT = "absent"  # rien n'est écrit
    ILLISIBLE = "illisible"  # quelque chose est écrit, mais n'a pas pu être lu


# Un champ est soit lu, soit absent, soit illisible : mypy oblige à traiter les trois cas
type Champ[T] = T | Manque


class NomChamp(Enum):
    """Champs d'une ligne. Les valeurs sont les noms des attributs."""

    DATE = "date"
    CLIENT = "client"
    ARTICLE = "article"
    QUANTITE = "quantite"
    PRIX = "prix"
    TOTAL = "total"
    PAYE = "paye"
    RESTE = "reste"
    MONTANT = "montant"


class LigneInvalide(ValueError):
    """La ligne est construite de façon ambiguë : c'est une erreur du programme, pas du commerçant."""


def _verifier_date(valeur: Champ[dt.date]) -> None:
    """
    Refuse une date avec heure.

    @param valeur - date lue ou manque
    @throws LigneInvalide si la valeur est un datetime
    """
    # datetime hérite de date : mypy l'accepte, mais la comparer à une date lève une erreur
    if isinstance(valeur, dt.datetime):
        raise LigneInvalide("La date d'une ligne ne doit pas contenir d'heure")


def _verifier_a_confirmer(ligne: "Ligne") -> None:
    """
    @throws LigneInvalide si un champ à confirmer n'a pas de valeur, ou n'existe pas dans cette ligne
    """
    if any(isinstance(getattr(ligne, nom.value, Manque.ABSENT), Manque) for nom in ligne.a_confirmer):
        raise LigneInvalide("Seule une valeur lue peut être à confirmer")


def _verifier_texte(valeur: Champ[str]) -> None:
    """
    Refuse un texte vide, qui doit être déclaré ABSENT.

    @param valeur - texte lu ou manque
    @throws LigneInvalide si le texte ne contient que des espaces
    """
    if isinstance(valeur, str) and not valeur.strip():
        raise LigneInvalide("Un texte vide doit être déclaré ABSENT")


@dataclass(frozen=True, slots=True, kw_only=True)
class Vente:
    """Vente écrite dans le cahier. Non modifiable : une correction crée une autre ligne."""

    date: Champ[dt.date] = Manque.ABSENT
    client: Champ[str] = Manque.ABSENT
    article: Champ[str] = Manque.ABSENT
    quantite: Champ[Quantite] = Manque.ABSENT
    prix: Champ[Montant] = Manque.ABSENT
    total: Champ[Montant] = Manque.ABSENT
    paye: Champ[Montant] = Manque.ABSENT
    reste: Champ[Montant] = Manque.ABSENT
    # Valeurs lues par une machine, que personne n'a encore regardées (D-029)
    a_confirmer: frozenset[NomChamp] = frozenset()

    def __post_init__(self) -> None:
        """
        Refuse les constructions ambiguës.

        @throws LigneInvalide si la date contient une heure ou si un texte est vide
        """
        _verifier_a_confirmer(self)
        _verifier_date(self.date)
        _verifier_texte(self.client)
        _verifier_texte(self.article)


@dataclass(frozen=True, slots=True, kw_only=True)
class Remboursement:
    """Paiement d'une dette ancienne, comme « Awa a payé 5 000 ». Ce n'est pas une vente (M-11)."""

    date: Champ[dt.date] = Manque.ABSENT
    client: Champ[str] = Manque.ABSENT
    montant: Champ[Montant] = Manque.ABSENT
    a_confirmer: frozenset[NomChamp] = frozenset()

    def __post_init__(self) -> None:
        """
        Refuse les constructions ambiguës.

        @throws LigneInvalide si la date contient une heure ou si le client est vide
        """
        _verifier_a_confirmer(self)
        _verifier_date(self.date)
        _verifier_texte(self.client)


type Ligne = Vente | Remboursement
