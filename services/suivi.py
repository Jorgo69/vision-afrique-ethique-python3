"""
Donne un numéro à chaque demande et écrit son résultat dans les journaux (D-037).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 23:11
@ Description: En-tête X-Request-ID, ligne de fin, réponse standard en cas de panne

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 18:54
"""
import json
import logging
import time
import uuid

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from core.errors import ErrorCode, get_error_response
from core.logger import appareil_courant, numero_demande, setup_logger
from services.adresse import chemin
from services.debit import CHEMINS_LIBRES
from services.guide import est_un_guide

logger = setup_logger(__name__)

METHODES = frozenset({"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"})


class Suivi:
    """
    Entoure toute l'application, limites comprises, pour qu'aucune réponse ne parte sans numéro.

    Le numéro est toujours créé ici. Celui de l'appelant est ignoré : il pourrait copier celui d'un
    autre, ou écrire du faux texte dans les journaux.
    """

    def __init__(self, app: ASGIApp) -> None:
        """@param app - application à suivre"""
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """
        Transmet la demande, ajoute X-Request-ID à la réponse et écrit une ligne de fin.

        @throws l'erreur d'origine si la réponse avait déjà commencé, car on ne peut plus la remplacer
        """
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        numero = str(uuid.uuid4())
        numero_demande.set(numero)
        # Repartir de zéro : une connexion gardée ouverte peut servir à un autre appareil
        appareil_courant.set(None)
        debut = time.perf_counter()
        # À lire maintenant : le choix de la route modifie l'adresse notée dans la demande
        adresse = chemin(scope)
        statut: int | None = None
        code: str | None = None

        async def envoyer(message: Message) -> None:
            """Ajoute le numéro à la réponse, et relève son statut et son code d'erreur."""
            nonlocal statut, code
            if message["type"] == "http.response.start":
                statut = message["status"]
                message["headers"] = [*message.get("headers", []), (b"x-request-id", numero.encode())]
            elif statut is not None and statut >= 400 and code is None:
                code = _code_erreur(message.get("body", b""))
            await send(message)

        try:
            await self.app(scope, receive, envoyer)
        except Exception:
            # Sans ce filet, la panne contourne notre code et part sans numéro ni format standard
            logger.error("Panne inattendue", exc_info=True)
            if statut is not None:
                raise
            panne = JSONResponse({"detail": get_error_response(ErrorCode.INTERNAL_ERROR)}, status_code=500)
            await panne(scope, receive, envoyer)
        finally:
            champs = {
                "methode": scope["method"] if scope["method"] in METHODES else "AUTRE",
                "route": _route(scope, adresse),
                # Sans statut, l'appelant est parti avant la réponse
                "statut": statut,
                "code": code,
                "duree_ms": round((time.perf_counter() - debut) * 1000),
            }
            # La surveillance et le guidage appellent ces routes sans arrêt : ne pas noyer le reste
            banale = adresse in CHEMINS_LIBRES or (est_un_guide(scope) and statut == 200)
            niveau = logging.DEBUG if banale else logging.INFO
            logger.log(niveau, "Demande terminée", extra={"champs": champs})


def _route(scope: Scope, adresse: str) -> str:
    """
    Retrouve la route déclarée, jamais l'adresse reçue, qui peut contenir n'importe quoi.

    @returns la route, ou « inconnue »
    """
    declaree = getattr(scope.get("route"), "path", None)
    if isinstance(declaree, str):
        return declaree
    # Demande refusée avant le choix de la route : ne reprendre l'adresse que si elle est déclarée telle quelle
    application = scope.get("app")
    connues = application.openapi()["paths"] if application else {}
    return adresse if adresse in connues else "inconnue"


def _code_erreur(corps: bytes) -> str | None:
    """
    Lit le code d'une réponse d'erreur standard.

    @returns le code, ou None si la réponse a une autre forme (erreur 404 ou 422 de FastAPI)
    """
    try:
        return ErrorCode(json.loads(corps)["detail"]["error"]["code"]).value
    except (ValueError, KeyError, TypeError):
        return None
