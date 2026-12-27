"""
Routes d'accès à un cahier : créer, changer la clé, récupérer, supprimer.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:19
@ Description: POST /cahiers et la suite (T-05)

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 11:04
"""
from fastapi import APIRouter, Depends, Response
from limits import RateLimitItemPerHour

from api.dependances import limiter
from api.ecriture_cahier import CahierId, Cle
from api.modeles_cahier import CahierCree, CahierRetrouve, NouveauSecours, NouvelleCle, Recuperation
from cahier.stockage import acces
from cahier.stockage.base import ecrire
from services.debit import Debit

# Assez pour essayer et se tromper, pas pour remplir le disque
CREATIONS = Debit(RateLimitItemPerHour(20))
# Un propriétaire se trompe quelques fois en recopiant son papier, pas plus
RECUPERATIONS = Debit(RateLimitItemPerHour(10))


def sans_cache(response: Response) -> None:
    """Interdit à tout intermédiaire de garder une réponse : elle contient des clés, des noms ou des dettes."""
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(prefix="/cahiers", tags=["Cahier"], dependencies=[Depends(sans_cache)])


@router.post(
    "", response_model=CahierCree, status_code=201, summary="Crée un cahier vide",
    dependencies=[Depends(limiter(CREATIONS))],
)
def creer() -> CahierCree:
    """
    Crée un cahier, sans compte ni numéro de téléphone.

    La clé et le code de secours ne sont **montrés qu'ici** : l'API n'en garde qu'une empreinte.
    Sans la clé et sans le code, le cahier est perdu.
    """
    with ecrire() as connexion:
        ouverture = acces.creer(connexion)
    return CahierCree(id=ouverture.cahier_id, cle=ouverture.cle, code_secours=ouverture.secours)


@router.post(
    "/recuperation", response_model=CahierRetrouve, summary="Retrouve un cahier avec le seul code de secours",
    dependencies=[Depends(limiter(RECUPERATIONS))],
)
def retrouver(demande: Recuperation) -> CahierRetrouve:
    """
    Pour un nouveau téléphone, quand il ne reste que le papier.

    Donne l'identifiant du cahier et une nouvelle clé, et bloque l'ancienne. 10 essais par heure.
    """
    with ecrire() as connexion:
        cahier_id, cle = acces.retrouver(connexion, demande.code_secours)
        return CahierRetrouve(id=cahier_id, cle=cle)


@router.post("/{cahier_id}/cle", response_model=NouvelleCle, summary="Change la clé d'accès")
def changer_cle(cahier_id: CahierId, cle: Cle) -> NouvelleCle:
    """Donne une nouvelle clé et bloque l'ancienne, par exemple après l'avoir montrée à quelqu'un."""
    with ecrire() as connexion:
        acces.autoriser(connexion, cahier_id, cle)
        return NouvelleCle(cle=acces.changer_cle(connexion, cahier_id))


@router.post("/{cahier_id}/secours", response_model=NouveauSecours, summary="Change le code de secours")
def changer_secours(cahier_id: CahierId, cle: Cle) -> NouveauSecours:
    """Donne un nouveau code et bloque l'ancien, par exemple si le papier est perdu ou a été vu."""
    with ecrire() as connexion:
        acces.autoriser(connexion, cahier_id, cle)
        return NouveauSecours(code_secours=acces.changer_secours(connexion, cahier_id))


@router.post(
    "/{cahier_id}/recuperation", response_model=NouvelleCle, summary="Récupère un cahier avec le code de secours",
    dependencies=[Depends(limiter(RECUPERATIONS))],
)
def recuperer(cahier_id: CahierId, demande: Recuperation) -> NouvelleCle:
    """
    Donne une nouvelle clé et bloque l'ancienne : un téléphone volé n'ouvre plus le cahier.

    Le code reste valable. Minuscules, espaces et tirets oubliés sont acceptés. 10 essais par heure.
    """
    with ecrire() as connexion:
        return NouvelleCle(cle=acces.recuperer(connexion, cahier_id, demande.code_secours))


@router.delete("/{cahier_id}", status_code=204, summary="Supprime un cahier pour toujours")
def supprimer(cahier_id: CahierId, cle: Cle) -> None:
    """Efface le cahier et tout ce qu'il contient. **Aucun retour en arrière** : exporter d'abord."""
    with ecrire() as connexion:
        acces.autoriser(connexion, cahier_id, cle)
        acces.supprimer(connexion, cahier_id)
