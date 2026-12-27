"""
Codes d'erreur standardisés pour l'API.
Chaque erreur a un code unique et un message clair.

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 23:28

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:24
"""

from typing import Any

from core.codes_erreur import ErrorCode
from core.messages_erreur import ERROR_MESSAGES

__all__ = ["ErrorCode", "get_error_response"]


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


def get_error_response(code: ErrorCode, photo: int | None = None) -> dict[str, Any]:
    """
    Récupère une réponse d'erreur formatée.

    Args:
        code: Code d'erreur
        photo: Numéro de la photo en cause, à partir de 1, quand la demande en contient plusieurs

    Returns:
        Dict formaté avec code, message et détails
    """
    error_info = ERROR_MESSAGES.get(code, {
        "message": "Erreur inconnue",
        "details": "Une erreur inattendue est survenue."
    })

    reponse = APIError.format_error(
        code=code,
        message=error_info["message"],
        details=error_info.get("details")
    )
    if photo is not None:
        reponse["error"]["photo"] = photo
    return reponse
