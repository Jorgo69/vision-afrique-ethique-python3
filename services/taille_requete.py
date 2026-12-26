"""
Coupe les envois trop gros pendant leur réception (E-012).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 21:37
@ Description: Limite de taille appliquée avant que l'API ne lise le contenu
"""
from fastapi import HTTPException
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from core.errors import ErrorCode, get_error_response


class LimiteTaille:
    """
    Refuse toute requête dont le contenu dépasse une taille maximale.

    Placée devant l'application : sans elle, un envoi de 200 Mo est reçu en entier avant d'être refusé.
    """

    def __init__(self, app: ASGIApp, maximum: int) -> None:
        """
        @param app - application à protéger
        @param maximum - nombre d'octets acceptés, enveloppe du formulaire comprise
        """
        self.app = app
        self.maximum = maximum

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """
        Transmet la requête, ou répond 400 IMAGE_TOO_LARGE.

        @throws HTTPException dans la lecture du contenu, que FastAPI traduit en réponse
        """
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        detail = get_error_response(ErrorCode.IMAGE_TOO_LARGE)

        # Taille annoncée trop grande : répondre sans rien lire
        if self._annonce_trop(scope):
            await JSONResponse({"detail": detail}, status_code=400)(scope, receive, send)
            return

        recus = 0

        async def recevoir() -> Message:
            """Compte les octets reçus, car l'annonce peut manquer ou mentir."""
            nonlocal recus
            message = await receive()
            recus += len(message.get("body", b""))
            if recus > self.maximum:
                raise HTTPException(status_code=400, detail=detail)
            return message

        await self.app(scope, recevoir, send)

    def _annonce_trop(self, scope: Scope) -> bool:
        """
        Compare la taille annoncée à la limite.

        @returns False si l'annonce est absente ou illisible : le comptage prendra le relais
        """
        annonce = dict(scope["headers"]).get(b"content-length", b"")
        # Au-delà de 19 chiffres, inutile de convertir : aucun envoi réel n'est aussi gros
        return annonce.isdigit() and (len(annonce) > 19 or int(annonce) > self.maximum)
