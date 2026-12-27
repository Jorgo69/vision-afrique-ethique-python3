"""
Endpoints de l'API de reconnaissance faciale.
Gestion d'erreurs améliorée avec codes standardisés.

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 22:06

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 11:15
"""

from collections.abc import Iterator
from contextlib import contextmanager

import numpy as np
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from numpy.typing import NDArray

from api.dependances import acces_visage, reserver_place
from core.errors import ErrorCode, get_error_response
from core.models import MatchResponse, TokenizeResponse
from security import TokenRefuse, chiffrer_empreinte, dechiffrer_empreinte, meme_personne
from services.controle_image import ImageRefusee, controler_image
from services.execution import hors_boucle
from services.face_extractor import empreinte_du_visage

# Limites de sécurité
MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_CONTENT_TYPES = ["image/jpeg", "image/jpg", "image/png", "image/webp"]

# Création du routeur
router = APIRouter(
    prefix="/face",
    tags=["Visage"],
    # Sur le routeur : une nouvelle route visage est protégée et limitée d'office
    dependencies=[Depends(acces_visage), Depends(reserver_place)],
)


# ============================================
# FONCTION UTILITAIRE : Validation d'Image
# ============================================

async def validate_image(image: UploadFile, numero: int | None = None) -> bytes:
    """
    Valide une image uploadée.

    Args:
        image: Fichier envoyé par l'appelant
        numero: Numéro de la photo, à partir de 1, quand la demande en contient plusieurs

    Returns:
        bytes: Les bytes de l'image si valide

    Raises:
        HTTPException: Si l'image est invalide
    """
    image_bytes = await image.read()

    if len(image_bytes) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=get_error_response(ErrorCode.IMAGE_TOO_LARGE, numero)
        )

    try:
        # Hors de la boucle : un fichier piégé peut être long à parcourir
        await hors_boucle(controler_image, image_bytes)
    except ImageRefusee as e:
        # Le contenu décide. Le type annoncé ne sert qu'à mieux expliquer un refus.
        illisible = e.code is ErrorCode.IMAGE_CORRUPTED
        mauvais_type = illisible and image.content_type not in ALLOWED_CONTENT_TYPES
        code = ErrorCode.INVALID_IMAGE_FORMAT if mauvais_type else e.code
        raise HTTPException(status_code=400, detail=get_error_response(code, numero)) from e

    return image_bytes


# ============================================
# FONCTION UTILITAIRE : Analyse commune aux routes
# ============================================

@contextmanager
def traduire_erreurs() -> Iterator[None]:
    """
    Donne les mêmes codes d'erreur à toutes les routes qui analysent des photos.

    Raises:
        HTTPException: 400 si une photo est refusée, 500 si l'analyse échoue
    """
    try:
        yield

    except ImageRefusee as e:
        # Photo inutilisable : le code dit pourquoi, et son message quoi faire
        raise HTTPException(status_code=400, detail=get_error_response(e.code, e.photo)) from e

    except RuntimeError as e:
        # Le service signale ainsi un modèle absent ou une détection en panne
        raise HTTPException(
            status_code=500,
            detail=get_error_response(ErrorCode.MODEL_NOT_LOADED)
        ) from e

    except Exception as e:
        # Erreur inattendue : ne rien révéler de sa cause à l'appelant
        raise HTTPException(
            status_code=500,
            detail=get_error_response(ErrorCode.EXTRACTION_FAILED)
        ) from e


async def analyser_image(image: UploadFile) -> NDArray[np.float32]:
    """
    Valide puis analyse une image.

    Args:
        image: Fichier envoyé par l'appelant

    Returns:
        NDArray: L'empreinte du visage, à ne jamais renvoyer à l'appelant

    Raises:
        HTTPException: Si la photo est refusée ou si l'analyse échoue
    """
    image_bytes = await validate_image(image)
    with traduire_erreurs():
        return await hors_boucle(empreinte_du_visage, image_bytes)


# ============================================
# ROUTE 1 : /tokenize
# ============================================

@router.post(
    "/tokenize",
    response_model=TokenizeResponse,
    status_code=200,
    summary="Crée un token à partir d'un visage"
)
async def tokenize_face(
    image: UploadFile = File(..., description="Image JPEG, PNG ou WebP (max 10MB)")
) -> TokenizeResponse:
    """
    Calcule l'empreinte du visage et la renvoie chiffrée, dans un token à garder par l'application.

    Rien n'est conservé par l'API. Le token est une donnée biométrique : demander l'accord de la personne.

    **Codes d'erreur possibles :**
    - `NO_FACE_DETECTED` : Aucun visage dans l'image
    - `MULTIPLE_FACES` : Plusieurs visages, passants compris
    - `FACE_TOO_SMALL` : Visage de moins de 40 pixels de large
    - `FACE_BLURRY` : Visage flou
    - `IMAGE_TOO_LARGE` : Image > 10MB
    - `IMAGE_DIMENSIONS_TOO_LARGE` : Image > 50 mégapixels
    - `IMAGE_CORRUPTED` : Image illisible
    - `INVALID_IMAGE_FORMAT` : Format non supporté
    - `IMAGE_TOO_SMALL` : Dimensions < 200x200
    - `MODEL_NOT_LOADED` : Modèles absents ou en panne
    """

    empreinte = await analyser_image(image)
    return TokenizeResponse(token=chiffrer_empreinte(empreinte))


# ============================================
# ROUTE 2 : /match
# ============================================

@router.post(
    "/match",
    response_model=MatchResponse,
    status_code=200,
    summary="Dit si une photo et un token viennent de la même personne"
)
async def match_face_token(
    image: UploadFile = File(..., description="Image à vérifier"),
    token_reference: str = Form(..., description="Token reçu de `/face/tokenize`")
) -> MatchResponse:
    """
    Compare le visage d'une photo à celui d'un token.

    **Limites :** sans preuve de vie, la photo d'une photo passe : préférer `/face/verifier`. Ne pas s'en servir seul pour un
    paiement ou un accès. Précision mesurée sur des photos publiques, pas encore sur des visages africains.

    **Codes d'erreur possibles :**
    - Mêmes codes que `/tokenize`
    - `INVALID_TOKEN` : Token abîmé, modifié, ou créé avec une clé inconnue
    """

    # Le token d'abord : inutile d'analyser une photo si on ne peut pas la comparer
    try:
        reference = dechiffrer_empreinte(token_reference)
    except TokenRefuse as e:
        raise HTTPException(status_code=400, detail=get_error_response(ErrorCode.INVALID_TOKEN)) from e

    empreinte = await analyser_image(image)

    # Répondre oui ou non seulement : la ressemblance exacte aiderait à fabriquer un faux visage
    if meme_personne(reference, empreinte):
        return MatchResponse(
            match_found=True,
            detail="Correspondance trouvée : les deux visages se ressemblent assez."
        )
    return MatchResponse(
        match_found=False,
        detail="Le visage ne correspond pas au token de référence."
    )
