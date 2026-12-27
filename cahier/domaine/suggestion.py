"""
Valeurs calculées, proposées au commerçant et jamais appliquées seules (M-05, M-12).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 14:08
@ Description: Suggestions pour total, paiement, prix et quantité

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:46
"""
from dataclasses import dataclass

from cahier.domaine.ligne import Manque, NomChamp, Vente
from cahier.domaine.montant import PLAFOND, Montant
from cahier.domaine.quantite import (
    MILLIEMES_PAR_UNITE,
    PLAFOND_MILLIEMES,
    ProduitImpossible,
    Quantite,
    prix_total,
)


@dataclass(frozen=True, slots=True)
class Suggestion:
    """Valeur possible pour un champ. Le domaine n'offre volontairement aucun moyen de l'appliquer."""

    champ: NomChamp
    # Un texte pour un nom de client
    valeur: Montant | Quantite | str


def prix_exact(total: Montant, quantite: Quantite) -> Montant | None:
    """
    Retrouve le prix unitaire à partir du total.

    @param total - total de la ligne
    @param quantite - quantité vendue
    @returns le prix, ou None s'il n'est pas un nombre entier de francs

    post: __return__ is None or prix_total(quantite, __return__) == total
    """
    prix, reste = divmod(total.francs * MILLIEMES_PAR_UNITE, quantite.milliemes)
    # Une très petite quantité peut donner un prix démesuré : ne rien proposer
    return Montant(prix) if reste == 0 and prix <= PLAFOND else None


def quantite_exacte(total: Montant, prix: Montant) -> Quantite | None:
    """
    Retrouve la quantité à partir du total.

    @param total - total de la ligne
    @param prix - prix d'une unité
    @returns la quantité, ou None si elle n'est pas exacte au millième ou pas représentable

    post: __return__ is None or prix_total(__return__, prix) == total
    """
    # Prix nul : n'importe quelle quantité conviendrait, donc aucune n'est proposée
    if prix.francs == 0:
        return None
    milliemes, reste = divmod(total.francs * MILLIEMES_PAR_UNITE, prix.francs)
    return Quantite(milliemes) if reste == 0 and 1 <= milliemes <= PLAFOND_MILLIEMES else None


def suggerer(vente: Vente) -> tuple[Suggestion, ...]:
    """
    Propose une valeur quand une seule est possible.

    @param vente - vente lue, jamais modifiée
    @returns les suggestions ; vide si rien ne manque ou si plusieurs réponses sont possibles
    """
    produit: Montant | None = None
    if isinstance(vente.quantite, Quantite) and isinstance(vente.prix, Montant):
        calcul = prix_total(vente.quantite, vente.prix)
        # Pas de produit en francs entiers : le commerçant doit trancher avant tout calcul (M-10)
        if isinstance(calcul, ProduitImpossible):
            return ()
        produit = calcul

    # Les totaux que le reste de la ligne permet de calculer
    possibles: set[int] = set()
    if produit is not None:
        possibles.add(produit.francs)
    if isinstance(vente.paye, Montant) and isinstance(vente.reste, Montant):
        possibles.add(vente.paye.francs + vente.reste.francs)

    if not isinstance(vente.total, Montant):
        return _suggerer_total(vente, possibles)
    # Rien ne contredit le total écrit : il peut servir à retrouver les autres champs.
    # Un payé ou un reste plus grand que lui est aussi une contradiction (E-007).
    if possibles <= {vente.total.francs} and not _depasse(vente, vente.total.francs):
        return _suggerer_autour(vente, vente.total)
    # Total contredit par le produit et confirmé par rien : c'est le zéro oublié.
    # Sans produit, l'erreur peut aussi venir du payé ou du reste : on se tait.
    if produit is not None and vente.total.francs not in possibles:
        return _suggerer_total(vente, possibles)
    return ()


def _depasse(vente: Vente, total: int) -> bool:
    """
    Dit si le payé ou le reste écrit dépasse un total, ce qui est impossible.

    @param vente - vente lue
    @param total - total à examiner, en francs
    @returns True si l'un des deux dépasse
    """
    return any(isinstance(v, Montant) and v.francs > total for v in (vente.paye, vente.reste))


def _suggerer_total(vente: Vente, possibles: set[int]) -> tuple[Suggestion, ...]:
    """
    Propose un total si tous les calculs possibles donnent le même.

    @param vente - vente lue
    @param possibles - totaux calculés à partir des autres champs
    @returns une suggestion, ou rien en cas de contradiction
    """
    if len(possibles) != 1:
        return ()
    (total,) = possibles
    # Un total inférieur à ce qui est déjà payé ou dû remplacerait une erreur par une autre
    if total > PLAFOND or _depasse(vente, total):
        return ()
    return (Suggestion(NomChamp.TOTAL, Montant(total)),)


def _suggerer_autour(vente: Vente, total: Montant) -> tuple[Suggestion, ...]:
    """
    Propose les autres champs à partir d'un total que rien ne contredit.

    @param vente - vente lue
    @param total - total écrit, au moins égal au payé et au reste
    @returns les suggestions de paiement, de prix ou de quantité
    """
    suggestions: list[Suggestion] = []

    if vente.paye is Manque.ABSENT and vente.reste is Manque.ABSENT:
        # M-12 : aucune mention de dette, on propose « tout payé »
        suggestions += [Suggestion(NomChamp.PAYE, total), Suggestion(NomChamp.RESTE, Montant(0))]
    elif isinstance(vente.paye, Montant) and isinstance(vente.reste, Manque):
        suggestions.append(Suggestion(NomChamp.RESTE, Montant(total.ecart(vente.paye))))
    elif isinstance(vente.reste, Montant) and isinstance(vente.paye, Manque):
        suggestions.append(Suggestion(NomChamp.PAYE, Montant(total.ecart(vente.reste))))

    # Prix et quantité sont facultatifs : proposés seulement si quelque chose est écrit mais illisible
    if vente.prix is Manque.ILLISIBLE and isinstance(vente.quantite, Quantite):
        prix = prix_exact(total, vente.quantite)
        if prix is not None:
            suggestions.append(Suggestion(NomChamp.PRIX, prix))
    elif vente.quantite is Manque.ILLISIBLE and isinstance(vente.prix, Montant):
        quantite = quantite_exacte(total, vente.prix)
        if quantite is not None:
            suggestions.append(Suggestion(NomChamp.QUANTITE, quantite))
    return tuple(suggestions)
