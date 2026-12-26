"""
Endpoints de l'API de reconnaissance faciale.
Gestion d'erreurs améliorée avec codes standardisés.

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 22:06
"""

from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from core.errors import ErrorCode, get_error_response
from core.models import FaceExtractionResponse, MatchResponse, TokenizeResponse
from security import hash_embedding, verify_token
from services.controle_image import ImageRefusee, controler_image
from services.execution import FilePleine, hors_boucle, place_d_analyse
from services.face_extractor import Caracteristiques, extract_features_from_image

# Limites de sécurité
MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_CONTENT_TYPES = ["image/jpeg", "image/jpg", "image/png", "image/webp"]
# Délai conseillé quand la file est pleine : le temps qu'une dizaine d'analyses se terminent
ATTENTE_FILE_PLEINE = 10


async def reserver_place() -> AsyncIterator[None]:
    """
    Garde une place dans la file jusqu'à la fin de la demande.

    Raises:
        HTTPException: 503 SERVER_BUSY si trop d'analyses attendent déjà
    """
    try:
        with place_d_analyse():
            yield
    except FilePleine as e:
        raise HTTPException(
            status_code=503,
            detail=get_error_response(ErrorCode.SERVER_BUSY),
            headers={"Retry-After": str(ATTENTE_FILE_PLEINE)},
        ) from e


# Création du routeur
router = APIRouter(
    prefix="/face",
    tags=["Extraction"],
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
# FONCTION UTILITAIRE : Analyse commune aux trois routes
# ============================================

async def analyser_image(image: UploadFile) -> Caracteristiques:
    """
    Valide puis analyse une image, avec les mêmes codes d'erreur pour toutes les routes.

    Args:
        image: Fichier envoyé par l'appelant

    Returns:
        Caracteristiques: L'âge, le genre et l'embedding du visage

    Raises:
        HTTPException: Si l'image est refusée, l'analyse échoue ou aucun visage n'est trouvé
    """
    image_bytes = await validate_image(image)

    try:
        features = await hors_boucle(extract_features_from_image, image_bytes)

    except RuntimeError as e:
        # Le service signale ainsi un modèle absent ou une détection en panne
        raise HTTPException(
            status_code=500,
            detail=get_error_response(ErrorCode.MODEL_NOT_LOADED)
        ) from e

    except ValueError as e:
        # Le service met le code dans le message : le retrouver pour accuser l'image et non l'API
        for code in (ErrorCode.IMAGE_CORRUPTED, ErrorCode.IMAGE_TOO_SMALL):
            if code.value in str(e):
                raise HTTPException(status_code=400, detail=get_error_response(code)) from e
        raise HTTPException(
            status_code=500,
            detail=get_error_response(ErrorCode.EXTRACTION_FAILED)
        ) from e

    except Exception as e:
        # Erreur inattendue : ne rien révéler de sa cause à l'appelant
        raise HTTPException(
            status_code=500,
            detail=get_error_response(ErrorCode.EXTRACTION_FAILED)
        ) from e

    # Une image valide sans visage n'est pas une panne, mais aucune route ne peut continuer
    if features is None:
        raise HTTPException(
            status_code=400,
            detail=get_error_response(ErrorCode.NO_FACE_DETECTED)
        )

    return features


# ============================================
# ROUTE 1 : /extract
# ============================================

@router.post(
    "/extract",
    response_model=FaceExtractionResponse,
    status_code=200,
    summary="Extrait les features biométriques d'un visage"
)
async def extract_features(
    image: UploadFile = File(..., description="Image JPEG, PNG ou WebP (max 10MB)")
) -> FaceExtractionResponse:
    """
    Extrait l'âge, le genre et l'embedding biométrique d'un visage.

    **Codes d'erreur possibles :**
    - `NO_FACE_DETECTED` : Aucun visage dans l'image
    - `IMAGE_TOO_LARGE` : Image > 10MB
    - `IMAGE_DIMENSIONS_TOO_LARGE` : Image > 50 mégapixels
    - `IMAGE_CORRUPTED` : Image illisible
    - `INVALID_IMAGE_FORMAT` : Format non supporté
    - `IMAGE_TOO_SMALL` : Dimensions < 200x200
    - `MODEL_NOT_LOADED` : Modèle non initialisé
    """

    features = await analyser_image(image)

    # Retourne les features
    return FaceExtractionResponse(
        age=features["age"],
        gender=features["gender"],
        embedding=features["embedding"]
    )


# ============================================
# ROUTE 2 : /tokenize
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
    Extrait les features et génère un token Argon2 irréversible.

    **Le token peut être stocké en base de données de manière sécurisée.**
    L'embedding biométrique brut n'est JAMAIS retourné.

    **Codes d'erreur possibles :**
    - Mêmes codes que `/extract`
    - `HASHING_FAILED` : Échec de la génération du token
    """

    features = await analyser_image(image)

    # Hachage de l'embedding
    embedding_brut = features["embedding"]

    try:
        security_token = await hors_boucle(hash_embedding, embedding_brut)

    except RuntimeError as e:
        raise HTTPException(
            status_code=500,
            detail=get_error_response(ErrorCode.HASHING_FAILED)
        ) from e

    # Retourne le token et les métadonnées (SANS l'embedding)
    return TokenizeResponse(
        age=features["age"],
        gender=features["gender"],
        token=security_token
    )


# ============================================
# ROUTE 3 : /match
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

    features = await analyser_image(image)

    # Vérification du token
    embedding_brut_actuel = features["embedding"]

    try:
        is_match = await hors_boucle(verify_token, embedding_brut_actuel, token_reference)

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
