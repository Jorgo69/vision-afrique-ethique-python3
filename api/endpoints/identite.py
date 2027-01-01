"""
Contrôle d'identité : la pièce, son portrait et la personne présente (T-17).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 16:15
@ Description: POST /identite/verifier

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 21:34
"""
import datetime as dt
from collections.abc import Sequence
from typing import Annotated
from zoneinfo import ZoneInfo

import numpy as np
from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from numpy.typing import NDArray
from pydantic import BaseModel, Field

from api.dependances import acces_visage, reserver_place
from api.endpoints.face import MAX_IMAGE_SIZE, traduire_erreurs
from api.endpoints.vivant import Challenge, Photos, photos_du_defi
from core.config import settings
from core.errors import ErrorCode, get_error_response
from identite.decision import Raison, Verdict, Visage, decider
from identite.lecture import lire_piece
from identite.mrz import Format, Piece
from security import meme_personne
from services.controle_image import ImageRefusee
from services.conversion import en_images
from services.execution import hors_boucle
from services.face_extractor import analyser_visage
from services.preuve_de_vie import correspond

router = APIRouter(
    prefix="/identite", tags=["Identité"], dependencies=[Depends(acces_visage), Depends(reserver_place)]
)

# Le portrait ne sert à rien, mais la photo est saine : un humain regardera
_PORTRAIT_INUTILISABLE = frozenset(
    {ErrorCode.NO_FACE_DETECTED, ErrorCode.MULTIPLE_FACES, ErrorCode.FACE_TOO_SMALL, ErrorCode.FACE_BLURRY}
)


class PieceLue(BaseModel):
    """Ce que disent les lignes codées. Numéro et dates contrôlés ; **nom et prénoms non contrôlés par la norme**."""

    format: Format
    emetteur: str = Field(description="Pays, en trois lettres", examples=["BEN"])
    numero: str
    nom: str
    prenoms: str
    nationalite: str
    naissance: dt.date
    sexe: str | None
    expiration: dt.date
    nom_coupe: bool = Field(description="Nom ou prénoms peut-être incomplets : la pièce manque de place")


class ControleIdentite(BaseModel):
    """Réponse de POST /identite/verifier."""

    verdict: Verdict
    raisons: list[Raison] = Field(description="Vide seulement pour « correspond »")
    piece: PieceLue | None


async def _ouvrir(fichier: UploadFile) -> list[bytes]:
    """
    @returns les images du fichier, deux au plus
    @throws HTTPException 400 si le fichier n'est pas utilisable
    """
    try:
        return await hors_boucle(en_images, await fichier.read())
    except ImageRefusee as e:
        raise HTTPException(status_code=400, detail=get_error_response(e.code)) from e


def _comparer(pages: Sequence[bytes], personne: Sequence[NDArray[np.float32]]) -> Visage:
    """
    @param pages - face de la pièce, ou pages du PDF : le portrait est sur la première où un visage se lit
    @returns la comparaison avec cette page
    """
    return next((v for page in pages if (v := _comparer_page(page, personne)) is not Visage.ILLISIBLE), Visage.ILLISIBLE)


def _comparer_page(contenu: bytes, personne: Sequence[NDArray[np.float32]]) -> Visage:
    """
    @param contenu - photo de la face de la pièce qui porte le portrait
    @param personne - empreintes des photos du défi, la première de face
    @throws ImageRefusee si la photo elle-même est mauvaise
    """
    try:
        portrait = analyser_visage(contenu, piece=True).empreinte
    except ImageRefusee as e:
        if e.code in _PORTRAIT_INUTILISABLE:
            return Visage.ILLISIBLE
        raise
    if not meme_personne(personne[0], portrait):
        return Visage.DIFFERENT
    return Visage.IDENTIQUE if correspond(personne, portrait) else Visage.INCERTAIN


def _lire(contenus: Sequence[bytes], jour: dt.date) -> Piece | None:
    """@returns la pièce lue. Le verso d'abord : c'est là que sont les lignes codées d'une carte"""
    return next((lue for contenu in reversed(contenus) if (lue := lire_piece(contenu, jour))), None)


@router.post("/verifier", response_model=ControleIdentite, summary="Compare une pièce d'identité à la personne présente")
async def verifier(
    response: Response,
    challenge: Challenge,
    photos: Photos,
    piece: Annotated[UploadFile, File(description="Face avec le portrait, ou PDF avec les deux faces")],
    verso: Annotated[UploadFile | None, File(description="Autre face, si les lignes codées y sont")] = None,
) -> ControleIdentite:
    """
    Lit la pièce, compare son portrait à la personne qui vient de faire les mouvements du défi, et rend un verdict.

    - `correspond` : tout est lu, juste et valable
    - `ne_correspond_pas` : le visage est différent
    - `a_verifier` : **un humain doit regarder**, voir `raisons`

    Demander d'abord un défi à `/face/defis`. Tous les fichiers ensemble : 10 Mo au plus. Rien n'est conservé.
    La pièce peut être en JPEG, PNG, WebP, PDF, HEIC, AVIF, TIFF ou BMP. Les photos du défi : JPEG, PNG ou WebP.

    **Limites :** ne reconnaît pas une fausse pièce bien imitée, et a les mêmes limites que `/face/verifier`.
    Ne jamais refuser quelqu'un automatiquement sur ce seul résultat.
    """
    fichiers = [piece, *([verso] if verso else [])]
    if sum(fichier.size or 0 for fichier in [*fichiers, *photos]) > MAX_IMAGE_SIZE:
        raise HTTPException(status_code=400, detail=get_error_response(ErrorCode.IMAGE_TOO_LARGE))
    # Avant le défi, qui ne sert qu'une fois : un mauvais fichier ne doit pas le faire perdre
    ouverts = [await _ouvrir(fichier) for fichier in fichiers]
    personne, _ = await photos_du_defi(challenge, photos)

    jour = dt.datetime.now(ZoneInfo(settings.FUSEAU)).date()
    with traduire_erreurs():
        visage = await hors_boucle(_comparer, ouverts[0], personne)
        lue = await hors_boucle(_lire, [page for pages in ouverts for page in pages], jour)

    decision = decider(lue, visage, jour)
    # Nom, numéro et date de naissance : aucune copie chez un intermédiaire
    response.headers["Cache-Control"] = "no-store"
    return ControleIdentite(
        verdict=decision.verdict,
        raisons=list(decision.raisons),
        piece=PieceLue.model_validate(lue, from_attributes=True) if lue else None,
    )
