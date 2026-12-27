"""
Contrôle d'une ligne : cohérente, ou à vérifier avec toutes les raisons.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 14:08
@ Description: Règles M-02, M-03, M-07, M-10, M-12 et M-13

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:41
"""
import datetime as dt
from dataclasses import dataclass
from enum import Enum

from cahier.domaine.ligne import Champ, Ligne, Manque, NomChamp, Remboursement, Vente
from cahier.domaine.montant import Montant
from cahier.domaine.quantite import ProduitImpossible, Quantite, RaisonProduit, prix_total

# Au-delà d'un an, une date est plus probablement mal lue que vraie (D-019)
AGE_MAXIMAL = dt.timedelta(days=365)


class Raison(Enum):
    """Pourquoi une ligne est à vérifier."""

    CHAMP_ILLISIBLE = "champ_illisible"
    CHAMP_ABSENT = "champ_absent"
    CALCUL_FAUX = "calcul_faux"  # M-02
    PRODUIT_NON_ENTIER = "produit_non_entier"  # M-10
    PRODUIT_HORS_PLAFOND = "produit_hors_plafond"
    PAIEMENT_FAUX = "paiement_faux"  # M-03
    PAIEMENT_NON_PRECISE = "paiement_non_precise"  # M-12
    DATE_FUTURE = "date_future"  # M-07
    DATE_TROP_ANCIENNE = "date_trop_ancienne"  # M-07
    LECTURE_A_CONFIRMER = "lecture_a_confirmer"  # M-14


@dataclass(frozen=True, slots=True)
class Constat:
    """Une raison de vérifier, et le champ à regarder en premier."""

    raison: Raison
    champ: NomChamp


def controler(ligne: Ligne, date_envoi: dt.date) -> tuple[Constat, ...]:
    """
    Applique toutes les règles à une ligne.

    @param ligne - vente ou remboursement lu
    @param date_envoi - jour d'envoi de la photo, fourni par l'appelant : aucune horloge cachée
    @returns tous les constats ; un résultat vide veut dire que la ligne est cohérente
    """
    constats = _illisibles(ligne) + _controler_date(ligne.date, date_envoi)
    # Dans l'ordre des champs : un ensemble n'en a pas
    constats += [Constat(Raison.LECTURE_A_CONFIRMER, nom) for nom in NomChamp if nom in ligne.a_confirmer]
    if isinstance(ligne, Remboursement):
        return tuple(constats + _controler_remboursement(ligne))
    return tuple(constats + _controler_calcul(ligne) + _controler_paiement(ligne) + _controler_debiteur(ligne))


def _illisibles(ligne: Ligne) -> list[Constat]:
    """
    Signale chaque champ illisible, même facultatif : il cache peut-être une information.

    @param ligne - ligne à contrôler
    @returns un constat par champ illisible
    """
    valeurs: dict[NomChamp, object] = {NomChamp.DATE: ligne.date, NomChamp.CLIENT: ligne.client}
    if isinstance(ligne, Remboursement):
        valeurs[NomChamp.MONTANT] = ligne.montant
    else:
        valeurs |= {
            NomChamp.ARTICLE: ligne.article,
            NomChamp.QUANTITE: ligne.quantite,
            NomChamp.PRIX: ligne.prix,
            NomChamp.TOTAL: ligne.total,
            NomChamp.PAYE: ligne.paye,
            NomChamp.RESTE: ligne.reste,
        }
    return [Constat(Raison.CHAMP_ILLISIBLE, nom) for nom, v in valeurs.items() if v is Manque.ILLISIBLE]


def _controler_date(date: Champ[dt.date], date_envoi: dt.date) -> list[Constat]:
    """
    Applique la règle M-07.

    @param date - date écrite dans le cahier
    @param date_envoi - jour d'envoi de la photo
    @returns un constat si la date est absente, future ou trop ancienne
    """
    if date is Manque.ABSENT:
        return [Constat(Raison.CHAMP_ABSENT, NomChamp.DATE)]
    # Illisible : déjà signalé, et rien à comparer
    if isinstance(date, Manque):
        return []
    if date > date_envoi:
        return [Constat(Raison.DATE_FUTURE, NomChamp.DATE)]
    if date_envoi - date > AGE_MAXIMAL:
        return [Constat(Raison.DATE_TROP_ANCIENNE, NomChamp.DATE)]
    return []


def _controler_remboursement(ligne: Remboursement) -> list[Constat]:
    """
    Exige le nom et le montant : sans eux, impossible de savoir quelle dette baisse (M-13).

    @param ligne - remboursement à contrôler
    @returns un constat par information absente
    """
    champs: tuple[tuple[NomChamp, object], ...] = (
        (NomChamp.CLIENT, ligne.client),
        (NomChamp.MONTANT, ligne.montant),
    )
    return [Constat(Raison.CHAMP_ABSENT, nom) for nom, valeur in champs if valeur is Manque.ABSENT]


def _controler_calcul(vente: Vente) -> list[Constat]:
    """
    Applique les règles M-02 et M-10.

    @param vente - vente à contrôler
    @returns un constat si le total manque, est faux, ou ne peut pas être calculé en francs entiers
    """
    constats = [Constat(Raison.CHAMP_ABSENT, NomChamp.TOTAL)] if vente.total is Manque.ABSENT else []

    # Sans quantité ou sans prix, il n'y a pas de produit à comparer
    if not (isinstance(vente.quantite, Quantite) and isinstance(vente.prix, Montant)):
        return constats

    produit = prix_total(vente.quantite, vente.prix)
    if isinstance(produit, ProduitImpossible):
        non_entier = produit.raison is RaisonProduit.NON_ENTIER
        raison = Raison.PRODUIT_NON_ENTIER if non_entier else Raison.PRODUIT_HORS_PLAFOND
        constats.append(Constat(raison, NomChamp.TOTAL))
    elif isinstance(vente.total, Montant) and vente.total != produit:
        constats.append(Constat(Raison.CALCUL_FAUX, NomChamp.TOTAL))
    return constats


def _controler_paiement(vente: Vente) -> list[Constat]:
    """
    Applique les règles M-03 et M-12.

    @param vente - vente à contrôler
    @returns les constats sur ce qui est payé et ce qui reste dû
    """
    # Rien d'écrit : ne pas supposer que c'est payé, le demander
    if vente.paye is Manque.ABSENT and vente.reste is Manque.ABSENT:
        return [Constat(Raison.PAIEMENT_NON_PRECISE, NomChamp.PAYE)]

    constats: list[Constat] = []
    if vente.paye is Manque.ABSENT:
        constats.append(Constat(Raison.CHAMP_ABSENT, NomChamp.PAYE))
    if vente.reste is Manque.ABSENT:
        constats.append(Constat(Raison.CHAMP_ABSENT, NomChamp.RESTE))

    if isinstance(vente.total, Montant):
        lus = [valeur.francs for valeur in (vente.paye, vente.reste) if isinstance(valeur, Montant)]
        # Les deux sont lus : égalité exacte. Un seul est lu : il ne peut pas dépasser le total
        faux = sum(lus) != vente.total.francs if len(lus) == 2 else sum(lus) > vente.total.francs
        if faux:
            constats.append(Constat(Raison.PAIEMENT_FAUX, NomChamp.TOTAL))
    return constats


def _controler_debiteur(vente: Vente) -> list[Constat]:
    """
    Applique la règle M-13 : une dette sans nom ne pourra jamais être réclamée.

    @param vente - vente à contrôler
    @returns un constat s'il reste une somme due et qu'aucun client n'est écrit
    """
    dette = isinstance(vente.reste, Montant) and vente.reste.francs > 0
    if dette and vente.client is Manque.ABSENT:
        return [Constat(Raison.CHAMP_ABSENT, NomChamp.CLIENT)]
    return []
