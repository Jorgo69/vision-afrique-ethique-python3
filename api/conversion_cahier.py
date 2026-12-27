"""
Passe des modèles de l'API aux types du domaine, et retour.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:24
@ Description: Absent et illisible restent distincts dans les deux sens

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:52
"""
from collections.abc import Iterable

from api.modeles_page import (
    AnnulationModele,
    ConstatModele,
    ConstatMontre,
    EcritureModele,
    InscriptionModele,
    LigneModele,
    LigneMontree,
    PageMontree,
    PageSaisie,
    RemboursementModele,
    SignatureModele,
    SuggestionModele,
    VenteModele,
)
from cahier.domaine.coherence import Constat
from cahier.domaine.journal import Annulation, Ecriture
from cahier.domaine.ligne import Champ, Ligne, Manque, NomChamp, Remboursement, Vente
from cahier.domaine.montant import Montant
from cahier.domaine.page import Page
from cahier.domaine.quantite import Quantite
from cahier.domaine.validation import Signature, a_corriger
from cahier.export import quantite_decimale
from cahier.service import PageControlee


def _quantite(texte: str) -> Quantite:
    """
    Lit une quantité décimale sans passer par un nombre à virgule (M-10).

    @throws QuantiteInvalide si elle est nulle ou démesurée
    """
    unites, _, decimales = texte.replace(",", ".").partition(".")
    return Quantite(int(unites) * 1000 + int(decimales.ljust(3, "0")))


def ligne_du_domaine(modele: LigneModele) -> Ligne:
    """
    @returns la ligne reçue, telle que le domaine la contrôle
    @throws QuantiteInvalide si la quantité est nulle ou démesurée
    """

    def champ[T](nom: NomChamp, valeur: T | None) -> Champ[T]:
        """@returns la valeur, ou la raison de son absence"""
        if valeur is not None:
            return valeur
        return Manque.ILLISIBLE if nom in modele.illisibles else Manque.ABSENT

    def montant(nom: NomChamp, valeur: int | None) -> Champ[Montant]:
        """@returns le montant, ou la raison de son absence"""
        return champ(nom, None if valeur is None else Montant(valeur))

    date, client = champ(NomChamp.DATE, modele.date), champ(NomChamp.CLIENT, modele.client)
    a_confirmer = frozenset(modele.a_confirmer)
    if isinstance(modele, RemboursementModele):
        return Remboursement(
            date=date,
            client=client,
            montant=montant(NomChamp.MONTANT, modele.montant),
            a_confirmer=a_confirmer,
        )
    return Vente(
        date=date,
        client=client,
        article=champ(NomChamp.ARTICLE, modele.article),
        quantite=champ(NomChamp.QUANTITE, None if modele.quantite is None else _quantite(modele.quantite)),
        prix=montant(NomChamp.PRIX, modele.prix),
        total=montant(NomChamp.TOTAL, modele.total),
        paye=montant(NomChamp.PAYE, modele.paye),
        reste=montant(NomChamp.RESTE, modele.reste),
        a_confirmer=a_confirmer,
    )


def page_du_domaine(saisie: PageSaisie) -> Page:
    """
    @returns la page reçue
    @throws QuantiteInvalide si une quantité est nulle ou démesurée
    """
    if saisie.total is not None:
        total: Champ[Montant] = Montant(saisie.total)
    else:
        total = Manque.ILLISIBLE if saisie.total_illisible else Manque.ABSENT
    return Page(tuple(ligne_du_domaine(ligne) for ligne in saisie.lignes), total)


def _valeur[T](champ: Champ[T]) -> T | None:
    """@returns la valeur, ou None si elle manque"""
    return None if isinstance(champ, Manque) else champ


def _francs(champ: Champ[Montant]) -> int | None:
    """@returns les francs, ou None s'ils manquent"""
    return None if isinstance(champ, Manque) else champ.francs


def ligne_montree(ligne: Ligne) -> VenteModele | RemboursementModele:
    """@returns la ligne, telle que l'application l'a envoyée"""
    illisibles = [nom for nom in NomChamp if getattr(ligne, nom.value, None) is Manque.ILLISIBLE]
    a_confirmer = [nom for nom in NomChamp if nom in ligne.a_confirmer]
    if isinstance(ligne, Remboursement):
        return RemboursementModele(
            type="remboursement",
            date=_valeur(ligne.date),
            client=_valeur(ligne.client),
            montant=_francs(ligne.montant),
            illisibles=illisibles,
            a_confirmer=a_confirmer,
        )
    quantite = _valeur(ligne.quantite)
    return VenteModele(
        type="vente",
        date=_valeur(ligne.date),
        client=_valeur(ligne.client),
        article=_valeur(ligne.article),
        quantite=None if quantite is None else quantite_decimale(quantite, "."),
        prix=_francs(ligne.prix),
        total=_francs(ligne.total),
        paye=_francs(ligne.paye),
        reste=_francs(ligne.reste),
        illisibles=illisibles,
        a_confirmer=a_confirmer,
    )


def constats_montres(constats: Iterable[Constat]) -> list[ConstatMontre]:
    """@returns les constats, toujours dans le même ordre"""
    tries = sorted(constats, key=lambda c: (c.champ.value, c.raison.value))
    return [ConstatMontre(raison=c.raison, champ=c.champ, a_corriger=a_corriger(c)) for c in tries]


def constats_du_domaine(modeles: Iterable[ConstatModele]) -> frozenset[Constat]:
    """@returns les constats acceptés par le commerçant"""
    return frozenset(Constat(modele.raison, modele.champ) for modele in modeles)


def _valeur_proposee(valeur: Montant | Quantite | str) -> int | str:
    """@returns la valeur, sous la forme attendue dans la ligne"""
    if isinstance(valeur, Montant):
        return valeur.francs
    return quantite_decimale(valeur, ".") if isinstance(valeur, Quantite) else valeur


def page_montree(page: PageControlee) -> PageMontree:
    """@returns la page avec ses défauts et ses propositions"""
    ecrite = page.brouillon.page
    return PageMontree(
        id=page.brouillon.id,
        version=page.brouillon.version,
        date_envoi=page.brouillon.date_envoi,
        lignes=[
            LigneMontree(
                ligne=ligne_montree(ligne.ligne),
                constats=constats_montres(ligne.constats),
                suggestions=[
                    SuggestionModele(champ=s.champ, valeur=_valeur_proposee(s.valeur)) for s in ligne.suggestions
                ],
            )
            for ligne in page.lignes
        ],
        total=_francs(ecrite.total),
        total_illisible=ecrite.total is Manque.ILLISIBLE,
        somme=page.controle.somme,
        raisons_page=sorted(page.controle.raisons, key=lambda raison: raison.value),
        lu=list(page.brouillon.lu),
    )


def _signature(signature: Signature) -> SignatureModele:
    """@returns l'auteur et l'heure"""
    return SignatureModele(auteur=signature.auteur, moment=signature.moment)


def ecriture_montree(ecriture: Ecriture, annulations: dict[int, int]) -> EcritureModele:
    """
    @param annulations - pour chaque écriture annulée, celle qui l'annule
    @returns l'écriture, avec ce qui lui est arrivé depuis
    """
    if isinstance(ecriture, Annulation):
        return AnnulationModele(
            numero=ecriture.numero,
            cible=ecriture.cible,
            motif=ecriture.motif,
            signature=_signature(ecriture.signature),
        )
    validee = ecriture.validee
    return InscriptionModele(
        numero=ecriture.numero,
        ligne=ligne_montree(validee.ligne),
        date_envoi=validee.date_envoi,
        acceptes=[
            ConstatModele(raison=c.raison, champ=c.champ)
            for c in sorted(validee.acceptes, key=lambda c: (c.champ.value, c.raison.value))
        ],
        signature=_signature(validee.signature),
        remplace=ecriture.remplace,
        annulee_par=annulations.get(ecriture.numero),
    )

