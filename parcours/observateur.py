"""
Note les étapes que l'API voit passer, sans que les routes le sachent.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:34
@ Description: Placé autour des routes, après la réponse, et sans effet s'il échoue
"""
import time

from starlette.concurrency import run_in_threadpool
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from core.logger import setup_logger
from parcours.evenements import ROUTES, Evenement, Resultat
from parcours.stockage import effacer_anciens, minute_actuelle, noter
from services.appareil import repere_parcours

logger = setup_logger(__name__)

# L'accord accompagne chaque demande : l'API n'a donc pas à retenir qui a dit oui
ENTETE = b"x-suivi-parcours"
ACCORD = b"oui"


def appareil_suivi(scope: Scope) -> str | None:
    """@returns le repère de l'appareil, ou None sans accord ou sans numéro vérifié"""
    recus = [valeur for nom, valeur in scope["headers"] if nom == ENTETE]
    appareil = scope.get("state", {}).get("appareil")
    return repere_parcours(appareil) if appareil and recus == [ACCORD] else None


class Observateur:
    """
    Regarde le résultat des routes connues. Ne lit jamais ni le contenu, ni l'adresse complète.

    Une étape est notée une fois la réponse partie : le suivi ne peut ni retarder ni bloquer une vente.
    """

    def __init__(self, app: ASGIApp) -> None:
        """@param app - application à observer"""
        self.app = app
        # Dernier jour où les vieilles étapes ont été effacées
        self._menage = -1

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Transmet la demande telle quelle, puis note l'étape."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        debut = time.perf_counter()
        # Une demande qui n'arrive pas à répondre est une panne
        statut = 500
        deja_faite = False

        async def envoyer(message: Message) -> None:
            """Relève le statut, sans rien changer."""
            nonlocal statut, deja_faite
            if message["type"] == "http.response.start":
                statut = message["status"]
                # Demande renvoyée après une coupure : l'étape a déjà été comptée
                deja_faite = any(nom == b"idempotent-replayed" for nom, _ in message.get("headers", []))
            await send(message)

        try:
            await self.app(scope, receive, envoyer)
        finally:
            duree = round((time.perf_counter() - debut) * 1000)
            if not deja_faite:
                await self._noter(scope, statut, duree)

    async def _noter(self, scope: Scope, statut: int, duree: int) -> None:
        """Garde l'étape si l'utilisateur est d'accord, et fait le ménage une fois par jour."""
        try:
            jour = minute_actuelle() // (24 * 60)
            if jour != self._menage:
                await run_in_threadpool(effacer_anciens)
                self._menage = jour
            etape = ROUTES.get((scope["method"], getattr(scope.get("route"), "path", "")))
            appareil = appareil_suivi(scope)
            if etape and appareil:
                resultat = Resultat.REUSSI if statut < 400 else Resultat.REFUSE if statut < 500 else Resultat.PANNE
                await run_in_threadpool(noter, [Evenement(appareil, etape, resultat, minute_actuelle(), duree)])
        except Exception as e:  # noqa: BLE001 - quelle que soit la panne, la vente passe avant le suivi
            logger.warning("Étape du parcours non notée", extra={"champs": {"panne": type(e).__name__}})
