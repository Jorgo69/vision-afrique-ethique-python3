"""
Photo d'une page de cahier : lue, puis oubliée (T-04).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:52
@ Description: POST /cahiers/{id}/photos

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 16:56
"""
import datetime as dt
import hashlib
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Path, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from sqlalchemy import Connection

from api.conversion_cahier import page_montree
from api.dependances import reserver_place
from api.ecriture_cahier import CahierId, Cle, Ecriture, maintenant
from api.endpoints.cahiers import sans_cache
from api.endpoints.face import validate_image
from api.modeles_page import PageLue
from cahier import service
from cahier.lecture.attente import LECTURES, Etat, Suivie, TropDeLectures
from cahier.lecture.photo import Conseil, PhotoLue, lire_photo
from cahier.stockage import acces, pages, photos
from cahier.stockage.base import ecrire, lire
from cahier.stockage.journal import ouvrir
from core.errors import ErrorCode, get_error_response
from services.choix_lecture import Lecture, lecture_choisie
from services.controle_image import ImageRefusee
from services.execution import hors_boucle

router = APIRouter(prefix="/cahiers/{cahier_id}", tags=["Cahier"])


class PhotoRecue(BaseModel):
    """Ce qui distingue une photo d'une autre."""

    empreinte: str


class LectureEnCours(BaseModel):
    """Lecture précise, faite en arrière-plan."""

    lecture: str
    etat: Etat
    page: str | None = Field(description="Page à relire avec `/pages/{page}`, une fois la lecture terminée")
    conseils: list[Conseil]
    erreur: dict[str, object] | None = Field(description="Raison de l'échec, au format habituel des erreurs")


# Entre deux questions de l'application. Une lecture dure deux à trois minutes
SECONDES_ENTRE_DEUX = 5


@router.post(
    "/photos",
    response_model=PageLue,
    status_code=201,
    summary="Lit la photo d'une page",
    responses={202: {"model": LectureEnCours, "description": "Modèle précis : lecture en arrière-plan"}},
    # La même file que les visages : une lecture occupe le serveur plusieurs secondes
    dependencies=[Depends(reserver_place)],
)
async def envoyer(demande: Ecriture, image: UploadFile = File(..., description="JPEG, PNG ou WebP, 10 Mo au plus")) -> Response:
    """
    Propose une page à partir d'une photo. **Rien n'entre dans les comptes** avant la validation.

    Chaque somme lue porte le constat `lecture_a_confirmer`. Ce qui n'est pas compris est `illisible`, jamais deviné.
    La photo n'est pas gardée. Le même fichier envoyé deux fois donne 409, avec la page déjà créée.

    Avec le modèle précis, la réponse est **202** : suivre ensuite `/lectures/{lecture}` jusqu'à `terminee` ou `echouee`.
    """
    contenu = await validate_image(image)
    recue = PhotoRecue(empreinte=hashlib.sha256(contenu).hexdigest())
    # Avant de lire : une demande renvoyée ou une photo connue ne doivent pas coûter plusieurs secondes
    deja = await run_in_threadpool(demande.deja, recue)
    if deja is not None:
        return deja
    await run_in_threadpool(_refuser_si_connue, demande.cahier_id, recue.empreinte)

    jour = maintenant().date()
    if lecture_choisie() is Lecture.PRECIS:
        return _en_arriere_plan(demande.cahier_id, recue.empreinte, contenu, jour)
    try:
        photo = await hors_boucle(lire_photo, contenu, jour)
    except ImageRefusee as e:
        raise HTTPException(400, get_error_response(e.code)) from e

    def agir(connexion: Connection) -> PageLue:
        """Garde la page et l'empreinte de la photo, ensemble."""
        brouillon = _garder(connexion, demande.cahier_id, recue.empreinte, photo, jour)
        controlee = service.controler_brouillon(brouillon, ouvrir(connexion, demande.cahier_id).journal)
        return PageLue(**page_montree(controlee).model_dump(), conseils=list(photo.conseils))

    return await run_in_threadpool(demande.une_fois, recue, agir, 201)


def _refuser_si_connue(cahier_id: str, empreinte: str) -> None:
    """@throws PhotoDejaEnvoyee si ce cahier a déjà reçu ce fichier"""
    with lire() as connexion:
        photos.refuser_si_connue(connexion, cahier_id, empreinte)


def _garder(connexion: Connection, cahier_id: str, empreinte: str, photo: PhotoLue, jour: dt.date) -> pages.Brouillon:
    """@returns la page proposée, gardée avec l'empreinte de sa photo"""
    brouillon = pages.creer(connexion, cahier_id, photo.lecture.page, jour, photo.lecture.texte)
    photos.noter(connexion, cahier_id, empreinte, brouillon.id)
    return brouillon


def _en_arriere_plan(cahier_id: str, empreinte: str, contenu: bytes, jour: dt.date) -> Response:
    """
    @returns 202 et de quoi suivre la lecture
    @throws HTTPException 503 SERVER_BUSY si trop de lectures attendent
    """

    def faire() -> tuple[str, tuple[Conseil, ...]]:
        """Lit la photo, puis garde la page."""
        photo = lire_photo(contenu, jour, precise=True)
        with ecrire() as connexion:
            return _garder(connexion, cahier_id, empreinte, photo, jour).id, photo.conseils

    try:
        suivie = LECTURES.lancer(cahier_id, empreinte, faire)
    except TropDeLectures as e:
        raise HTTPException(503, get_error_response(ErrorCode.SERVER_BUSY), {"Retry-After": "60"}) from e
    entetes = {"Cache-Control": "no-store", "Retry-After": str(SECONDES_ENTRE_DEUX)}
    return Response(_montree(suivie).model_dump_json(), 202, entetes, "application/json")


@router.get("/lectures/{lecture_id}", dependencies=[Depends(sans_cache)], summary="Où en est une lecture précise")
def suivre(cahier_id: CahierId, cle: Cle, lecture_id: Annotated[str, Path(max_length=64)]) -> LectureEnCours:
    """À redemander toutes les 5 secondes. Gardée une heure, et perdue si l'API redémarre : renvoyer alors la photo."""
    with lire() as connexion:
        acces.autoriser(connexion, cahier_id, cle)
    suivie = LECTURES.trouver(cahier_id, lecture_id)
    if suivie is None:
        raise HTTPException(404, get_error_response(ErrorCode.READING_NOT_FOUND))
    return _montree(suivie)


def _montree(suivie: Suivie) -> LectureEnCours:
    """@returns la lecture, telle que l'application la voit"""
    erreur = get_error_response(suivie.erreur)["error"] if suivie.erreur else None
    return LectureEnCours(lecture=suivie.id, etat=suivie.etat, page=suivie.page, conseils=list(suivie.conseils), erreur=erreur)
