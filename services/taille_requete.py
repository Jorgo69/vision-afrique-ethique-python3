"""
Coupe les envois trop gros pendant leur réception (E-012).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 21:37
@ Description: Limite de taille appliquée avant que l'API ne lise le contenu

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:52

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 18:03
"""
import re

from fastapi import HTTPException
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from core.errors import ErrorCode, get_error_response
from services.adresse import chemin


class LimiteTaille:
    """
    Refuse toute requête dont le contenu dépasse une taille maximale.

    Placée devant l'application : sans elle, un envoi de 200 Mo est reçu en entier avant d'être refusé.
    """

    def __init__(self, app: ASGIApp, photos: int, texte: int, routes_photos: re.Pattern[str]) -> None:
        """
        @param app - application à protéger
        @param photos - octets acceptés sur les routes qui reçoivent des photos, enveloppe du formulaire comprise
        @param texte - octets acceptés partout ailleurs
        @param routes_photos - adresses des routes qui reçoivent des photos
        """
        self.app = app
        self.photos = photos
        self.texte = texte
        self.routes_photos = routes_photos

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """
        Transmet la requête, ou répond 400 IMAGE_TOO_LARGE pour des photos, 413 REQUEST_TOO_LARGE sinon.

        @throws HTTPException dans la lecture du contenu, que FastAPI traduit en réponse
        """
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        photos = self.routes_photos.match(chemin(scope)) is not None
        maximum = self.photos if photos else self.texte
        statut = 400 if photos else 413
        detail = get_error_response(ErrorCode.IMAGE_TOO_LARGE if photos else ErrorCode.REQUEST_TOO_LARGE)

        # Taille annoncée trop grande : répondre sans rien lire
        if _annonce_trop(scope, maximum):
            await JSONResponse({"detail": detail}, status_code=statut)(scope, receive, send)
            return

        recus = 0

        async def recevoir() -> Message:
            """Compte les octets reçus, car l'annonce peut manquer ou mentir."""
            nonlocal recus
            message = await receive()
            recus += len(message.get("body", b""))
            if recus > maximum:
                raise HTTPException(status_code=statut, detail=detail)
            return message

        await self.app(scope, recevoir, send)


def _annonce_trop(scope: Scope, maximum: int) -> bool:
    """
    Compare la taille annoncée à la limite.

    @returns False si l'annonce est absente ou illisible : le comptage prendra le relais
    """
    annonce = dict(scope["headers"]).get(b"content-length", b"")
    # Au-delà de 19 chiffres, inutile de convertir : aucun envoi réel n'est aussi gros
    return annonce.isdigit() and (len(annonce) > 19 or int(annonce) > maximum)
