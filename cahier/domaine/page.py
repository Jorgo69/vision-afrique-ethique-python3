"""
Page de cahier et contrôle de son total écrit (règle M-04).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:12
@ Description: Compare la somme des ventes au total de page
"""
from dataclasses import dataclass
from enum import Enum

from cahier.domaine.ligne import Champ, Ligne, Manque, Vente
from cahier.domaine.montant import Montant


class RaisonPage(Enum):
    """Pourquoi le total d'une page est à vérifier."""

    TOTAL_FAUX = "total_faux"
    TOTAL_ILLISIBLE = "total_illisible"
    SOMME_IMPOSSIBLE = "somme_impossible"


@dataclass(frozen=True, slots=True)
class Page:
    """Lignes d'une page, dans l'ordre du cahier, et total écrit en bas s'il existe."""

    lignes: tuple[Ligne, ...]
    total: Champ[Montant] = Manque.ABSENT


@dataclass(frozen=True, slots=True)
class ControlePage:
    """Résultat du contrôle. `somme` vaut None si une vente n'a pas de total lisible."""

    somme: int | None
    raisons: frozenset[RaisonPage]


def controler_page(page: Page) -> ControlePage:
    """
    Compare la somme des ventes au total écrit.

    @param page - page à contrôler
    @returns la somme calculée, à montrer au commerçant, et les raisons de vérifier
    """
    # Les remboursements ne sont pas des ventes : ils n'entrent pas dans le total (D-024)
    totaux = [ligne.total for ligne in page.lignes if isinstance(ligne, Vente)]
    lus = [total.francs for total in totaux if isinstance(total, Montant)]
    # Un int et non un Montant : une somme démesurée doit s'afficher, pas faire échouer le contrôle
    somme = sum(lus) if len(lus) == len(totaux) else None

    if page.total is Manque.ILLISIBLE:
        return ControlePage(somme, frozenset({RaisonPage.TOTAL_ILLISIBLE}))
    if isinstance(page.total, Montant):
        if somme is None:
            return ControlePage(somme, frozenset({RaisonPage.SOMME_IMPOSSIBLE}))
        if somme != page.total.francs:
            return ControlePage(somme, frozenset({RaisonPage.TOTAL_FAUX}))
    return ControlePage(somme, frozenset())
