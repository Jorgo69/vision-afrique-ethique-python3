"""
Limite le nombre de demandes par adresse (F-08).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 22:06
@ Description: Compteur par adresse en mémoire, et refus 429 avant de lire le contenu
"""
import math
import time
from ipaddress import IPv6Address, ip_address, ip_network

from limits import RateLimitItemPerMinute
from limits.storage import MemoryStorage
from limits.strategies import MovingWindowRateLimiter
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from core.errors import ErrorCode, get_error_response

# La surveillance doit toujours répondre. Tout le reste compte, même une adresse inconnue :
# une route ajoutée plus tard sera donc protégée sans y penser.
CHEMINS_LIBRES = ("/", "/health")


class Debit:
    """Compte les demandes de chaque adresse sur la dernière minute, en mémoire."""

    def __init__(self, par_minute: int) -> None:
        """@param par_minute - demandes acceptées par minute et par adresse"""
        self._limite = RateLimitItemPerMinute(par_minute)
        self._stockage = MemoryStorage()
        self._compteur = MovingWindowRateLimiter(self._stockage)

    def attente(self, adresse: str) -> int | None:
        """
        Compte une demande.

        @param adresse - adresse réseau de l'appelant
        @returns None si elle est acceptée, sinon le nombre de secondes à attendre
        """
        appelant = _regrouper(adresse)
        if self._compteur.hit(self._limite, appelant):
            return None
        fin = self._compteur.get_window_stats(self._limite, appelant).reset_time
        return max(1, math.ceil(fin - time.time()))

    def vider(self) -> None:
        """Oublie toutes les demandes. Sert aux tests, qui partagent une seule adresse."""
        self._stockage.reset()


def _regrouper(adresse: str) -> str:
    """
    Ramène une adresse à l'appelant qu'elle désigne.

    @returns le réseau /64 pour IPv6, car un abonné en reçoit un entier ; sinon l'adresse
    """
    try:
        ip = ip_address(adresse)
    except ValueError:
        # Pas une adresse (socket local par exemple) : compter ce nom tel quel
        return adresse
    if not isinstance(ip, IPv6Address):
        return str(ip)
    # Une IPv4 écrite en IPv6 reste une IPv4 : sinon elles partageraient toutes le même compteur
    if ip.ipv4_mapped:
        return str(ip.ipv4_mapped)
    return str(ip_network((int(ip), 64), strict=False))


class LimiteDebit:
    """
    Refuse les demandes d'une adresse trop pressée, avant d'en lire le contenu.

    L'adresse est celle de la connexion. Aucun en-tête n'est lu, car l'appelant peut les inventer.
    Uvicorn, lui, les croit par défaut : le lancer avec --no-proxy-headers.
    """

    def __init__(self, app: ASGIApp, debit: Debit) -> None:
        """
        @param app - application à protéger
        @param debit - compteur à consulter
        """
        self.app = app
        self.debit = debit

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Transmet la requête, ou répond 429 TOO_MANY_REQUESTS avec le délai à attendre."""
        if scope["type"] == "http" and scope["path"] not in CHEMINS_LIBRES:
            client = scope.get("client")
            attente = self.debit.attente(client[0] if client else "inconnue")
            if attente is not None:
                refus = JSONResponse(
                    {"detail": get_error_response(ErrorCode.TOO_MANY_REQUESTS)},
                    status_code=429,
                    headers={"Retry-After": str(attente)},
                )
                await refus(scope, receive, send)
                return
        await self.app(scope, receive, send)
