"""
Limite le nombre de demandes par adresse (F-08).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 22:06
@ Description: Compteur par adresse en mémoire, et refus 429 avant de lire le contenu

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 18:03
"""
import math
import time
from collections.abc import Callable
from ipaddress import IPv6Address, ip_address, ip_network

from limits import RateLimitItem
from limits.storage import MemoryStorage
from limits.strategies import MovingWindowRateLimiter
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from core.errors import ErrorCode, get_error_response
from services.adresse import chemin

# La surveillance doit toujours répondre. Tout le reste compte, même une adresse inconnue :
# une route ajoutée plus tard sera donc protégée sans y penser.
CHEMINS_LIBRES = ("/", "/health")


class Debit:
    """Compte les demandes de chacun sur une durée glissante, en mémoire."""

    def __init__(self, limite: RateLimitItem) -> None:
        """@param limite - demandes acceptées et durée, par exemple 30 par minute"""
        self._limite = limite
        self._stockage = MemoryStorage()
        self._compteur = MovingWindowRateLimiter(self._stockage)

    def attente(self, cle: str) -> int | None:
        """
        Compte une demande.

        @param cle - qui est compté : une adresse ou un appareil
        @returns None si elle est acceptée, sinon le nombre de secondes à attendre
        """
        if self._compteur.hit(self._limite, cle):
            return None
        fin = self._compteur.get_window_stats(self._limite, cle).reset_time
        return max(1, math.ceil(fin - time.time()))

    def vider(self) -> None:
        """Oublie toutes les demandes. Sert aux tests, qui partagent les mêmes compteurs."""
        self._stockage.reset()


def cle_adresse(scope: Scope) -> str:
    """
    Désigne l'appelant par l'adresse de sa connexion.

    Aucun en-tête n'est lu, car l'appelant peut les inventer.
    Uvicorn, lui, les croit par défaut : le lancer avec --no-proxy-headers.
    """
    client = scope.get("client")
    return f"adresse:{_regrouper(client[0]) if client else 'inconnue'}"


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
    Refuse les demandes d'un appelant trop pressé, avant d'en lire le contenu.

    Placée plusieurs fois devant l'application, chaque fois avec une autre façon de compter.
    """

    def __init__(self, app: ASGIApp, debit: Debit, cle: Callable[[Scope], str | None]) -> None:
        """
        @param app - application à protéger
        @param debit - compteur à consulter
        @param cle - dit qui compter pour une demande, ou None si cette limite ne la concerne pas
        """
        self.app = app
        self.debit = debit
        self.cle = cle

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Transmet la requête, ou répond 429 TOO_MANY_REQUESTS avec le délai à attendre."""
        if scope["type"] == "http" and chemin(scope) not in CHEMINS_LIBRES:
            cle = self.cle(scope)
            attente = self.debit.attente(cle) if cle else None
            if attente is not None:
                refus = JSONResponse(
                    {"detail": get_error_response(ErrorCode.TOO_MANY_REQUESTS)},
                    status_code=429,
                    headers={"Retry-After": str(attente)},
                )
                await refus(scope, receive, send)
                return
        await self.app(scope, receive, send)
