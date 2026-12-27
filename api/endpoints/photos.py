"""
Photo d'une page de cahier : lue, puis oubliée (T-04).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:52
@ Description: POST /cahiers/{id}/photos
"""
import hashlib

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel
from sqlalchemy import Connection

from api.conversion_cahier import page_montree
from api.dependances import reserver_place
from api.ecriture_cahier import Ecriture, maintenant
from api.endpoints.face import validate_image
from api.modeles_page import PageLue
from cahier import service
from cahier.lecture.photo import lire_photo
from cahier.stockage import pages, photos
from cahier.stockage.base import lire
from cahier.stockage.journal import ouvrir
from core.errors import get_error_response
from services.controle_image import ImageRefusee
from services.execution import hors_boucle

router = APIRouter(prefix="/cahiers/{cahier_id}", tags=["Cahier"])


class PhotoRecue(BaseModel):
    """Ce qui distingue une photo d'une autre."""

    empreinte: str


@router.post(
    "/photos",
    response_model=PageLue,
    status_code=201,
    summary="Lit la photo d'une page",
    # La même file que les visages : une lecture occupe le serveur plusieurs secondes
    dependencies=[Depends(reserver_place)],
)
async def envoyer(demande: Ecriture, image: UploadFile = File(..., description="JPEG, PNG ou WebP, 10 Mo au plus")) -> Response:
    """
    Propose une page à partir d'une photo. **Rien n'entre dans les comptes** avant la validation.

    Chaque somme lue porte le constat `lecture_a_confirmer`. Ce qui n'est pas compris est `illisible`, jamais deviné.
    La photo n'est pas gardée. Le même fichier envoyé deux fois donne 409, avec la page déjà créée.
    """
    contenu = await validate_image(image)
    recue = PhotoRecue(empreinte=hashlib.sha256(contenu).hexdigest())
    # Avant de lire : une demande renvoyée ou une photo connue ne doivent pas coûter plusieurs secondes
    deja = await run_in_threadpool(demande.deja, recue)
    if deja is not None:
        return deja
    await run_in_threadpool(_refuser_si_connue, demande.cahier_id, recue.empreinte)

    jour = maintenant().date()
    try:
        photo = await hors_boucle(lire_photo, contenu, jour)
    except ImageRefusee as e:
        raise HTTPException(400, get_error_response(e.code)) from e

    def agir(connexion: Connection) -> PageLue:
        """Garde la page et l'empreinte de la photo, ensemble."""
        lecture = photo.lecture
        brouillon = pages.creer(connexion, demande.cahier_id, lecture.page, jour, lecture.texte)
        photos.noter(connexion, demande.cahier_id, recue.empreinte, brouillon.id)
        controlee = service.controler_brouillon(brouillon, ouvrir(connexion, demande.cahier_id).journal)
        return PageLue(**page_montree(controlee).model_dump(), conseils=list(photo.conseils))

    return await run_in_threadpool(demande.une_fois, recue, agir, 201)


def _refuser_si_connue(cahier_id: str, empreinte: str) -> None:
    """@throws PhotoDejaEnvoyee si ce cahier a déjà reçu ce fichier"""
    with lire() as connexion:
        photos.refuser_si_connue(connexion, cahier_id, empreinte)
