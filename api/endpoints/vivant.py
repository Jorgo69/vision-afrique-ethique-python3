"""
Routes avec preuve de vie : la personne tourne la tête dans un ordre tiré au hasard.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 09:58
@ Description: POST /face/defis, /face/enregistrer et /face/verifier (T-14)

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 11:15

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 21:34
"""
from collections.abc import Sequence
from typing import Annotated

import numpy as np
from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from numpy.typing import NDArray

from api.dependances import acces_visage, reserver_place
from api.endpoints.face import MAX_IMAGE_SIZE, traduire_erreurs, validate_image
from core.errors import ErrorCode, get_error_response
from core.models import ChallengeResponse, GuideResponse, MatchResponse, TokenizeResponse
from security import TokenRefuse, chiffrer_empreinte, dechiffrer_empreinte
from services.defi import DUREE, NOMBRE_ORDRES, DefiRefuse, creer_defi, utiliser_defi
from services.execution import hors_boucle
from services.guide import guider
from services.pose import Sens
from services.preuve_de_vie import correspond, verifier_photos

router = APIRouter(prefix="/face", tags=["Preuve de vie"], dependencies=[Depends(acces_visage)])

# Une image réduite par l'application, jamais la photo entière d'un téléphone
IMAGE_GUIDE_MAX = 2 * 1024 * 1024

type Photos = Annotated[
    list[UploadFile],
    File(
        min_length=NOMBRE_ORDRES,
        max_length=NOMBRE_ORDRES,
        description="Une photo par mouvement, dans l'ordre du défi. 10 Mo au total, jamais en miroir",
    ),
]
type Challenge = Annotated[str, Form(description="Défi reçu de `/face/defis`")]


async def photos_du_defi(challenge: str, photos: Sequence[UploadFile]) -> tuple[list[NDArray[np.float32]], Sequence[Sens]]:
    """
    Contrôle les fichiers, utilise le défi, puis analyse les photos.

    @param challenge - défi reçu
    @param photos - fichiers envoyés, un par mouvement
    @returns l'empreinte de chaque photo, à ne jamais renvoyer, et le sens demandé pour chacune
    @throws HTTPException avec le numéro de la photo en cause quand il y en a une
    """
    if sum(photo.size or 0 for photo in photos) > MAX_IMAGE_SIZE:
        raise HTTPException(status_code=400, detail=get_error_response(ErrorCode.IMAGE_TOO_LARGE))
    contenus = [await validate_image(photo, numero) for numero, photo in enumerate(photos, start=1)]

    # Après les contrôles de fichier, qui n'apprennent rien sur le visage, et avant l'analyse :
    # chaque essai coûte un défi, et les mêmes photos ne peuvent pas être renvoyées pendant ce temps
    try:
        ordres = utiliser_defi(challenge)
    except DefiRefuse as e:
        statut = 503 if e.code is ErrorCode.SERVER_BUSY else 400
        raise HTTPException(status_code=statut, detail=get_error_response(e.code)) from e

    with traduire_erreurs():
        return await hors_boucle(verifier_photos, contenus, ordres), ordres


@router.post(
    "/defis",
    response_model=ChallengeResponse,
    status_code=201,
    summary="Donne quatre mouvements de tête à faire"
)
async def creer(response: Response) -> ChallengeResponse:
    """
    Donne un défi : quatre mouvements tirés au hasard, valables 90 secondes et une seule fois.

    Prendre une photo par mouvement, puis les envoyer dans l'ordre à `/face/enregistrer` ou `/face/verifier`.

    **Gauche et droite sont celles de la personne.** Beaucoup de téléphones montrent la caméra avant
    en miroir : l'image envoyée, elle, ne doit pas être inversée.
    """
    defi = creer_defi()
    # Une copie gardée par un intermédiaire donnerait le même défi à deux personnes
    response.headers["Cache-Control"] = "no-store"
    return ChallengeResponse(
        challenge=defi.texte, moves=[ordre.value for ordre in defi.ordres], expires_in=DUREE
    )


@router.post(
    "/guide",
    response_model=GuideResponse,
    status_code=200,
    summary="Dit en direct si l'image de la caméra est bonne",
    dependencies=[Depends(reserver_place)]
)
async def juger(
    photo: Annotated[UploadFile, File(description="Image de la caméra, 960 pixels de côté conseillés, jamais en miroir")],
) -> GuideResponse:
    """
    Juge une image avec les mêmes limites que `/face/enregistrer` et `/face/verifier`. Ne dit rien de la personne
    et ne garde rien.

    À appeler plusieurs fois par seconde pendant le défi. Quand `problem` est null et que `direction` est le
    mouvement demandé, en juger deux autres : si aucune ne confirme le mouvement, continuer à chercher. Sinon, garder
    pour le défi **l'image même** au plus haut `sharpness`. Arrêter un mouvement qui n'est pas venu en 20 secondes.

    Le guidage a ses propres limites de débit. Un refus 429 ou 503 n'arrête pas le défi : attendre et renvoyer
    une image plus récente.
    """
    if (photo.size or 0) > IMAGE_GUIDE_MAX:
        raise HTTPException(status_code=400, detail=get_error_response(ErrorCode.IMAGE_TOO_LARGE))
    contenu = await validate_image(photo)
    with traduire_erreurs():
        conseil = await hors_boucle(guider, contenu)
    return GuideResponse(problem=conseil.probleme, direction=conseil.sens, turn=conseil.tourne, sharpness=conseil.nettete)


@router.post(
    "/enregistrer",
    response_model=TokenizeResponse,
    status_code=200,
    summary="Crée un token après une preuve de vie",
    dependencies=[Depends(reserver_place)]
)
async def enregistrer(challenge: Challenge, photos: Photos) -> TokenizeResponse:
    """
    Vérifie les quatre photos du défi, puis crée un token. Rien n'est conservé par l'API.

    Le token est le même type que celui de `/face/tokenize`. C'est une donnée biométrique :
    demander l'accord de la personne.

    **Codes d'erreur possibles :**
    - Mêmes codes que `/face/tokenize`, avec `photo` : le numéro de la photo en cause
    - `WRONG_HEAD_POSITION` : la photo `photo` ne montre pas le mouvement demandé
    - `DIFFERENT_PEOPLE` : les quatre photos ne montrent pas la même personne
    - `INVALID_CHALLENGE`, `CHALLENGE_EXPIRED`, `CHALLENGE_ALREADY_USED` : demander un autre défi
    """
    empreintes, _ = await photos_du_defi(challenge, photos)
    return TokenizeResponse(token=chiffrer_empreinte(empreintes[0]))


@router.post(
    "/verifier",
    response_model=MatchResponse,
    status_code=200,
    summary="Dit si la personne présente est celle du token",
    dependencies=[Depends(reserver_place)]
)
async def verifier(
    challenge: Challenge,
    photos: Photos,
    token_reference: Annotated[str, Form(description="Token reçu de `/face/enregistrer` ou `/face/tokenize`")],
) -> MatchResponse:
    """
    Vérifie les quatre photos du défi, puis compare la personne à celle du token.

    **Limites :** arrête une photo imprimée ou affichée sur un écran, mais pas une vidéo de la personne,
    plusieurs photos d'elle sous différents angles, un masque ou une fausse caméra.
    Ne pas s'en servir seul pour un paiement ou un accès.

    **Codes d'erreur possibles :**
    - Mêmes codes que `/face/enregistrer`
    - `INVALID_TOKEN` : token abîmé, modifié, ou créé avec une clé inconnue
    """
    # Le token d'abord : inutile d'user un défi si on ne peut rien comparer
    try:
        reference = dechiffrer_empreinte(token_reference)
    except TokenRefuse as e:
        raise HTTPException(status_code=400, detail=get_error_response(ErrorCode.INVALID_TOKEN)) from e

    empreintes, ordres = await photos_du_defi(challenge, photos)
    # Oui ou non seulement, comme /face/match
    if correspond(empreintes, reference, ordres):
        return MatchResponse(match_found=True, detail="La personne présente ressemble assez à celle du token.")
    return MatchResponse(match_found=False, detail="La personne présente ne correspond pas au token de référence.")
