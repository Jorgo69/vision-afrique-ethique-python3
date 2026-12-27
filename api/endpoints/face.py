"""
Endpoints de l'API de reconnaissance faciale.
Gestion d'erreurs améliorée avec codes standardisés.

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 22:06

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 08:58
"""

import numpy as np
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from numpy.typing import NDArray

from api.dependances import reserver_place
from core.errors import ErrorCode, get_error_response
from core.models import MatchResponse, TokenizeResponse
from security import hash_embedding, verify_token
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
    # Sur le routeur : une nouvelle route visage est limitée d'office
    dependencies=[Depends(reserver_place)],
)


# ============================================
# FONCTION UTILITAIRE : Validation d'Image
# ============================================

async def validate_image(image: UploadFile) -> bytes:
    """
    Valide une image uploadée.

    Returns:
        bytes: Les bytes de l'image si valide

    Raises:
        HTTPException: Si l'image est invalide
    """
    image_bytes = await image.read()

    if len(image_bytes) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=get_error_response(ErrorCode.IMAGE_TOO_LARGE)
        )

    try:
        # Hors de la boucle : un fichier piégé peut être long à parcourir
        await hors_boucle(controler_image, image_bytes)
    except ImageRefusee as e:
        # Le contenu décide. Le type annoncé ne sert qu'à mieux expliquer un refus.
        illisible = e.code is ErrorCode.IMAGE_CORRUPTED
        mauvais_type = illisible and image.content_type not in ALLOWED_CONTENT_TYPES
        code = ErrorCode.INVALID_IMAGE_FORMAT if mauvais_type else e.code
        raise HTTPException(status_code=400, detail=get_error_response(code)) from e

    return image_bytes


# ============================================
# FONCTION UTILITAIRE : Analyse commune aux routes
# ============================================

async def analyser_image(image: UploadFile) -> NDArray[np.float32]:
    """
    Valide puis analyse une image, avec les mêmes codes d'erreur pour toutes les routes.

    Args:
        image: Fichier envoyé par l'appelant

    Returns:
        NDArray: L'empreinte du visage, à ne jamais renvoyer à l'appelant

    Raises:
        HTTPException: Si la photo est refusée ou si l'analyse échoue
    """
    image_bytes = await validate_image(image)

    try:
        return await hors_boucle(empreinte_du_visage, image_bytes)

    except ImageRefusee as e:
        # Photo inutilisable : le code dit pourquoi, et son message quoi faire
        raise HTTPException(status_code=400, detail=get_error_response(e.code)) from e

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


# ============================================
# ROUTE 1 : /tokenize
# ============================================

@router.post(
    "/tokenize",
    response_model=TokenizeResponse,
    status_code=200,
    summary="Génère un token cryptographique sécurisé"
)
async def tokenize_face(
    image: UploadFile = File(..., description="Image JPEG, PNG ou WebP (max 10MB)")
) -> TokenizeResponse:
    """
    Calcule l'empreinte du visage et génère un token Argon2.

    L'empreinte brute n'est jamais renvoyée.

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
    - `HASHING_FAILED` : Échec de la génération du token
    """

    empreinte = await analyser_image(image)

    try:
        security_token = await hors_boucle(hash_embedding, empreinte.tolist())

    except RuntimeError as e:
        raise HTTPException(
            status_code=500,
            detail=get_error_response(ErrorCode.HASHING_FAILED)
        ) from e

    return TokenizeResponse(token=security_token)


# ============================================
# ROUTE 2 : /match
# ============================================

@router.post(
    "/match",
    response_model=MatchResponse,
    status_code=200,
    summary="Vérifie la correspondance visage-token"
)
async def match_face_token(
    image: UploadFile = File(..., description="Image à vérifier"),
    token_reference: str = Form(..., description="Token Argon2 de référence")
) -> MatchResponse:
    """
    Vérifie si le visage dans l'image correspond au token de référence.

    **Limite connue (E-001) :** seul le fichier identique est reconnu, pas une autre photo
    de la même personne. Ne pas utiliser pour authentifier.

    **Codes d'erreur possibles :**
    - Mêmes codes que `/tokenize`
    - `INVALID_TOKEN_FORMAT` : Token mal formé
    - `TOKEN_VERIFICATION_FAILED` : Token valide mais pas de correspondance
    """

    # Validation du token
    if not token_reference.startswith("$argon2id$"):
        raise HTTPException(
            status_code=400,
            detail=get_error_response(ErrorCode.INVALID_TOKEN_FORMAT)
        )

    empreinte = await analyser_image(image)

    try:
        is_match = await hors_boucle(verify_token, empreinte.tolist(), token_reference)

    except Exception as e:
        raise HTTPException(
            status_code=422,
            detail=get_error_response(ErrorCode.INVALID_TOKEN_FORMAT)
        ) from e

    # Retourne le résultat
    if is_match:
        return MatchResponse(
            match_found=True,
            detail="Correspondance d'identité vérifiée avec succès."
        )
    else:
        return MatchResponse(
            match_found=False,
            detail="Le visage ne correspond pas au token de référence."
        )
