"""
Codes d'erreur standardisés pour l'API.
Chaque erreur a un code unique et un message clair.

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 23:28

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 08:58
"""

from enum import Enum
from typing import Any


class ErrorCode(str, Enum):
    """Codes d'erreur de l'API."""

    # Erreurs d'image (400)
    NO_FACE_DETECTED = "NO_FACE_DETECTED"
    IMAGE_TOO_LARGE = "IMAGE_TOO_LARGE"
    IMAGE_DIMENSIONS_TOO_LARGE = "IMAGE_DIMENSIONS_TOO_LARGE"
    IMAGE_CORRUPTED = "IMAGE_CORRUPTED"
    INVALID_IMAGE_FORMAT = "INVALID_IMAGE_FORMAT"
    IMAGE_TOO_SMALL = "IMAGE_TOO_SMALL"
    MULTIPLE_FACES = "MULTIPLE_FACES"
    FACE_TOO_SMALL = "FACE_TOO_SMALL"
    FACE_BLURRY = "FACE_BLURRY"

    # Erreurs de token (400)
    INVALID_TOKEN_FORMAT = "INVALID_TOKEN_FORMAT"
    TOKEN_VERIFICATION_FAILED = "TOKEN_VERIFICATION_FAILED"

    # Erreurs serveur (500)
    MODEL_NOT_LOADED = "MODEL_NOT_LOADED"
    EXTRACTION_FAILED = "EXTRACTION_FAILED"
    HASHING_FAILED = "HASHING_FAILED"
    INTERNAL_ERROR = "INTERNAL_ERROR"

    # Erreurs de validation (422)
    MISSING_IMAGE = "MISSING_IMAGE"
    MISSING_TOKEN = "MISSING_TOKEN"

    # Appareil (401)
    INVALID_DEVICE_ID = "INVALID_DEVICE_ID"

    # Envois massifs (429 et 503)
    TOO_MANY_REQUESTS = "TOO_MANY_REQUESTS"
    SERVER_BUSY = "SERVER_BUSY"


class APIError:
    """Constructeur d'erreurs standardisées."""

    @staticmethod
    def format_error(code: ErrorCode, message: str, details: str | None = None) -> dict[str, Any]:
        """
        Formate une erreur en JSON standard.

        Args:
            code: Code d'erreur (enum)
            message: Message principal
            details: Détails supplémentaires (optionnel)

        Returns:
            Dict formaté pour FastAPI HTTPException
        """
        error = {
            "error": {
                "code": code.value,
                "message": message
            }
        }

        if details:
            error["error"]["details"] = details

        return error


# ============================================
# Messages d'Erreur Prédéfinis
# ============================================

ERROR_MESSAGES = {
    ErrorCode.NO_FACE_DETECTED: {
        "message": "Aucun visage détecté dans l'image",
        "details": "Assurez-vous que :\n- Le visage est visible et bien cadré\n- L'image est bien éclairée\n- La personne est assez proche de l'appareil"
    },

    ErrorCode.IMAGE_TOO_LARGE: {
        "message": "Image trop volumineuse",
        "details": "Taille maximale autorisée : 10 MB. Compressez l'image ou réduisez sa résolution."
    },

    ErrorCode.IMAGE_DIMENSIONS_TOO_LARGE: {
        "message": "Dimensions de l'image trop grandes",
        "details": "Maximum : 50 mégapixels, par exemple 8660 x 5773. Réduisez les dimensions ou reprenez la photo."
    },

    ErrorCode.IMAGE_CORRUPTED: {
        "message": "Image corrompue ou illisible",
        "details": "Le fichier ne peut pas être décodé. Vérifiez que c'est une image valide (JPEG, PNG, WebP)."
    },

    ErrorCode.INVALID_IMAGE_FORMAT: {
        "message": "Format d'image non supporté",
        "details": "Formats acceptés : JPEG (.jpg, .jpeg), PNG (.png), WebP (.webp)"
    },

    ErrorCode.IMAGE_TOO_SMALL: {
        "message": "Image trop petite",
        "details": "Dimensions minimales : 200x200 pixels. Utilisez une image de meilleure qualité."
    },

    ErrorCode.MULTIPLE_FACES: {
        "message": "Plusieurs visages dans l'image",
        "details": "Reprenez la photo avec une seule personne, sans passant derrière elle, ou recadrez l'image."
    },

    ErrorCode.FACE_TOO_SMALL: {
        "message": "Visage trop petit",
        "details": "Rapprochez-vous de l'appareil. Le visage doit mesurer au moins 40 pixels de large."
    },

    ErrorCode.FACE_BLURRY: {
        "message": "Visage flou",
        "details": "Essuyez l'objectif, tenez l'appareil sans bouger et reprenez la photo avec plus de lumière."
    },

    ErrorCode.INVALID_TOKEN_FORMAT: {
        "message": "Format de token invalide",
        "details": "Le token doit être au format Argon2 ($argon2id$...)"
    },

    ErrorCode.TOKEN_VERIFICATION_FAILED: {
        "message": "Échec de la vérification du token",
        "details": "Le token est valide mais ne correspond pas au visage fourni."
    },

    ErrorCode.MODEL_NOT_LOADED: {
        "message": "Reconnaissance de visage indisponible",
        "details": "Erreur serveur : les modèles ne répondent pas. Réessayez plus tard, puis signalez le problème."
    },

    ErrorCode.EXTRACTION_FAILED: {
        "message": "Échec de l'analyse du visage",
        "details": "Une erreur inattendue est survenue pendant le traitement de l'image."
    },

    ErrorCode.HASHING_FAILED: {
        "message": "Échec de la génération du token sécurisé",
        "details": "Erreur serveur : impossible de créer le token cryptographique."
    },

    ErrorCode.INTERNAL_ERROR: {
        "message": "Erreur inattendue",
        "details": "Réessayez. Si l'erreur continue, signalez-la avec le numéro de l'en-tête X-Request-ID."
    },

    ErrorCode.MISSING_IMAGE: {
        "message": "Image manquante",
        "details": "Vous devez fournir une image dans le champ 'image' de la requête."
    },

    ErrorCode.MISSING_TOKEN: {
        "message": "Token de référence manquant",
        "details": "Vous devez fournir un token dans le champ 'token_reference' de la requête."
    },

    ErrorCode.INVALID_DEVICE_ID: {
        "message": "Numéro d'appareil invalide",
        "details": "Demandez un nouveau numéro avec POST /appareils, puis envoyez-le dans l'en-tête X-Device-ID."
    },

    ErrorCode.TOO_MANY_REQUESTS: {
        "message": "Trop de demandes",
        "details": "Attendez le nombre de secondes indiqué par l'en-tête Retry-After avant de réessayer."
    },

    ErrorCode.SERVER_BUSY: {
        "message": "Service occupé",
        "details": "Trop d'analyses sont déjà en attente. Réessayez après le délai indiqué par l'en-tête Retry-After."
    }
}


def get_error_response(code: ErrorCode) -> dict[str, Any]:
    """
    Récupère une réponse d'erreur formatée.

    Args:
        code: Code d'erreur

    Returns:
        Dict formaté avec code, message et détails
    """
    error_info = ERROR_MESSAGES.get(code, {
        "message": "Erreur inconnue",
        "details": "Une erreur inattendue est survenue."
    })

    return APIError.format_error(
        code=code,
        message=error_info["message"],
        details=error_info.get("details")
    )
