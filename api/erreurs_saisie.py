"""
Réponse 422 quand une demande n'a pas la forme attendue, pour toutes les routes.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:26
@ Description: Dit où est l'erreur, sans recopier ce qui a été reçu
"""
import json

from fastapi import Request, Response
from fastapi.exceptions import RequestValidationError


async def saisie_refusee(_: Request, erreur: Exception) -> Response:
    """
    Garde la forme de FastAPI, sans la valeur reçue : elle peut contenir un nom, une clé ou une dette.

    @param erreur - erreurs trouvées par pydantic
    @returns la réponse 422
    """
    fautes = erreur.errors() if isinstance(erreur, RequestValidationError) else []
    detail = [{"type": faute["type"], "loc": faute["loc"], "msg": faute["msg"]} for faute in fautes]
    # ensure_ascii : un nom de champ peut contenir un demi-caractère, impossible à écrire en UTF-8 (E-019)
    return Response(json.dumps({"detail": detail}, ensure_ascii=True), 422, media_type="application/json")
