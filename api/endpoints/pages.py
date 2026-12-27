"""
Routes du cahier : saisir, valider, corriger, lire les dettes, exporter.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:24
@ Description: Le système propose, le commerçant décide (T-05)

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:46
"""
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response
from sqlalchemy import Connection

from api.conversion_cahier import (
    constats_du_domaine,
    ecriture_montree,
    ligne_du_domaine,
    page_du_domaine,
    page_montree,
)
from api.ecriture_cahier import CahierId, Cle, Ecriture, maintenant
from api.endpoints.cahiers import sans_cache
from api.modeles_page import (
    AnnulationDemandee,
    Correction,
    DetteModele,
    DettesMontrees,
    EcrituresMontrees,
    PageModifiee,
    PageMontree,
    PageSaisie,
    PagesMontrees,
    Validation,
)
from cahier import service
from cahier.domaine.journal import Ecriture as EcritureDuJournal
from cahier.domaine.journal import Journal
from cahier.domaine.validation import LigneValidee
from cahier.export import en_csv
from cahier.stockage import acces, pages
from cahier.stockage.base import lire
from cahier.stockage.journal import ouvrir

router = APIRouter(prefix="/cahiers/{cahier_id}", tags=["Cahier"], dependencies=[Depends(sans_cache)])

type PageId = Annotated[str, Path(max_length=64)]
type Numero = Annotated[int, Path(ge=1, le=10**9)]


def _journal(cahier_id: str, cle: str) -> Journal:
    """@returns le journal vérifié d'un cahier que cette clé ouvre"""
    with lire() as connexion:
        acces.autoriser(connexion, cahier_id, cle)
        return ouvrir(connexion, cahier_id).journal


def _ajoutees(ecritures: tuple[EcritureDuJournal, ...]) -> EcrituresMontrees:
    """@returns les écritures qui viennent d'entrer dans les comptes"""
    return EcrituresMontrees(ecritures=[ecriture_montree(e, {}) for e in ecritures], suivant=None)


@router.post("/pages", response_model=PageMontree, status_code=201, summary="Saisit une page")
def saisir(demande: Ecriture, saisie: PageSaisie) -> Response:
    """
    Enregistre une page de 100 lignes au plus, et dit ce qui est à vérifier.

    **Rien n'entre dans les comptes** avant la validation. Les suggestions sont à montrer, jamais appliquées seules.
    """

    def agir(connexion: Connection) -> PageMontree:
        """Garde la page, avec le jour du serveur."""
        page = page_du_domaine(saisie)
        brouillon = pages.creer(connexion, demande.cahier_id, page, maintenant().date())
        return page_montree(service.controler_brouillon(brouillon, ouvrir(connexion, demande.cahier_id).journal))

    return demande.une_fois(saisie, agir, 201)


@router.get("/pages", summary="Pages en attente de validation")
def lister(cahier_id: CahierId, cle: Cle) -> PagesMontrees:
    """Donne toutes les pages saisies qui ne sont pas encore dans les comptes."""
    with lire() as connexion:
        acces.autoriser(connexion, cahier_id, cle)
        attente = pages.lister(connexion, cahier_id)
        journal = ouvrir(connexion, cahier_id).journal
    return PagesMontrees(pages=[page_montree(service.controler_brouillon(b, journal)) for b in attente])


@router.get("/pages/{page_id}", summary="Relit une page en attente")
def relire(cahier_id: CahierId, page_id: PageId, cle: Cle) -> PageMontree:
    """Donne la page, ses constats et ses suggestions."""
    with lire() as connexion:
        acces.autoriser(connexion, cahier_id, cle)
        brouillon = pages.lire(connexion, cahier_id, page_id)
        return page_montree(service.controler_brouillon(brouillon, ouvrir(connexion, cahier_id).journal))


@router.put("/pages/{page_id}", response_model=PageMontree, summary="Corrige une page en attente")
def modifier(demande: Ecriture, page_id: PageId, saisie: PageModifiee) -> Response:
    """Remplace toute la page. `version` est celle affichée au commerçant : 409 si elle a changé depuis."""

    def agir(connexion: Connection) -> PageMontree:
        """Remplace la page si personne ne l'a changée."""
        page = page_du_domaine(saisie)
        brouillon = pages.remplacer(connexion, demande.cahier_id, page_id, saisie.version, page)
        return page_montree(service.controler_brouillon(brouillon, ouvrir(connexion, demande.cahier_id).journal))

    return demande.une_fois(saisie, agir)


@router.delete("/pages/{page_id}", status_code=204, summary="Jette une page en attente")
def jeter(demande: Ecriture, page_id: PageId) -> Response:
    """Efface une page jamais validée. Une page validée ne s'efface pas."""
    return demande.une_fois(None, lambda connexion: pages.effacer(connexion, demande.cahier_id, page_id), 204)


@router.post(
    "/pages/{page_id}/validation", response_model=EcrituresMontrees, status_code=201, summary="Valide une page"
)
def valider(demande: Ecriture, page_id: PageId, accord: Validation) -> Response:
    """
    Fait entrer toute la page dans les comptes, ou rien.

    Le commerçant accepte chaque constat, ligne par ligne. Une somme fausse ou inconnue ne s'accepte pas : elle se corrige.
    """

    def agir(connexion: Connection) -> EcrituresMontrees:
        """Valide exactement ce qui a été vu."""
        return _ajoutees(
            service.valider_page(
                connexion,
                demande.cahier_id,
                page_id,
                accord.version,
                [constats_du_domaine(constats) for constats in accord.acceptes],
                frozenset(accord.raisons_page),
                demande.signature(),
            )
        )

    return demande.une_fois(accord, agir, 201)


@router.get("/ecritures", summary="Lit le journal, par morceaux")
def ecritures(
    cahier_id: CahierId,
    cle: Cle,
    apres: Annotated[int, Query(ge=0, le=10**9, description="Dernier numéro déjà reçu")] = 0,
    limite: Annotated[int, Query(ge=1, le=500)] = 100,
) -> EcrituresMontrees:
    """Donne toutes les écritures, annulations comprises : rien ne disparaît jamais."""
    journal = _journal(cahier_id, cle)
    annulations = service.annulations(journal)
    # Les numéros se suivent à partir de 1 : le rang et le numéro disent la même chose
    morceau = journal.ecritures[apres : apres + limite]
    fin = apres + len(morceau)
    return EcrituresMontrees(
        ecritures=[ecriture_montree(e, annulations) for e in morceau],
        suivant=fin if fin < len(journal.ecritures) else None,
    )


@router.post(
    "/ecritures/{numero}/correction", response_model=EcrituresMontrees, status_code=201, summary="Corrige une écriture"
)
def corriger(demande: Ecriture, numero: Numero, correction: Correction) -> Response:
    """Annule la ligne et ajoute la bonne. **Les deux restent visibles**, avec le motif."""

    def agir(connexion: Connection) -> EcrituresMontrees:
        """Ajoute l'annulation et la nouvelle ligne ensemble."""
        signature = demande.signature()
        nouvelle = LigneValidee(
            ligne_du_domaine(correction.ligne),
            signature.moment.date(),
            constats_du_domaine(correction.acceptes),
            signature,
        )
        return _ajoutees(service.corriger(connexion, demande.cahier_id, numero, nouvelle, correction.motif))

    return demande.une_fois(correction, agir, 201)


@router.post(
    "/ecritures/{numero}/annulation", response_model=EcrituresMontrees, status_code=201, summary="Annule une écriture"
)
def annuler(demande: Ecriture, numero: Numero, annulation: AnnulationDemandee) -> Response:
    """Retire une ligne des comptes, par exemple une vente comptée deux fois. Elle reste visible dans le journal."""
    return demande.une_fois(
        annulation,
        lambda connexion: _ajoutees(
            service.annuler(connexion, demande.cahier_id, numero, annulation.motif, demande.signature())
        ),
        201,
    )


@router.get("/dettes", summary="Ce que doit chaque client")
def dettes(cahier_id: CahierId, cle: Cle) -> DettesMontrees:
    """« Awa » et « AWA » sont la même cliente. « Awa » et « Hawa » restent séparées. Négatif : le client a une avance."""
    liste = service.dettes(_journal(cahier_id, cle))
    return DettesMontrees(
        dettes=[DetteModele(client=d.client, montant=d.francs) for d in liste], total=sum(d.francs for d in liste)
    )


@router.get("/export.csv", summary="Exporte les lignes actives pour un tableur", response_class=Response)
def exporter(cahier_id: CahierId, cle: Cle) -> Response:
    """Fichier CSV pour Excel ou LibreOffice, en français. Les textes qui ressemblent à une formule sont neutralisés."""
    return Response(
        en_csv(_journal(cahier_id, cle)),
        media_type="text/csv; charset=utf-8",
        headers={"Cache-Control": "no-store", "Content-Disposition": 'attachment; filename="cahier.csv"'},
    )
