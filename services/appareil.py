"""
Crée et vérifie les numéros d'appareil (D-037).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 23:28
@ Description: Numéro au hasard signé par l'API, vérifié sans rien stocker

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:34

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 18:03
"""
import hashlib
import hmac
import re
import secrets
from base64 import urlsafe_b64encode

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from core.config import settings
from core.errors import ErrorCode, get_error_response
from core.logger import appareil_courant
from services.adresse import chemin
from services.debit import CHEMINS_LIBRES, cle_adresse

ENTETE = b"x-device-id"
CREATION = "/appareils"

# « a1 » : première version du format, pour pouvoir en changer sans confusion
_FORME = re.compile(r"(a1\.[A-Za-z0-9_-]{22})\.([A-Za-z0-9_-]{43})")


def _condenser(usage: str, texte: str) -> bytes:
    """
    Calcule un condensé que seule l'API peut produire.

    @param usage - rend les condensés de deux usages différents sans rapport entre eux
    @param texte - texte à condenser
    """
    # Un secret à part : la clé des visages ne sert qu'à les chiffrer
    cle = hmac.digest(settings.VISION_SECRET_PART1.encode(), usage.encode(), hashlib.sha256)
    return hmac.digest(cle, texte.encode(), hashlib.sha256)


def _en_texte(octets: bytes) -> str:
    """Écrit des octets avec des caractères sûrs dans un en-tête."""
    return urlsafe_b64encode(octets).rstrip(b"=").decode()


def creer_numero() -> str:
    """@returns un numéro neuf : 16 octets au hasard et leur signature, sans rien sur le téléphone"""
    base = f"a1.{_en_texte(secrets.token_bytes(16))}"
    return f"{base}.{_en_texte(_condenser('appareil-signature', base))}"


def numero_valide(numero: str) -> bool:
    """
    Vérifie que l'API a bien créé ce numéro.

    @param numero - valeur reçue, donc quelconque
    @returns False si la forme ou la signature est fausse
    """
    # La forme d'abord : un texte énorme ne coûte alors aucun calcul
    parties = _FORME.fullmatch(numero)
    if not parties:
        return False
    attendue = _en_texte(_condenser("appareil-signature", parties[1]))
    # Durée identique quelle que soit l'erreur : elle ne révèle pas les bons caractères
    return hmac.compare_digest(attendue, parties[2])


def forme_courte(numero: str) -> str:
    """@returns un repère stable pour les journaux, qui ne permet pas de retrouver le numéro"""
    return _condenser("appareil-journal", numero).hex()[:16]


def repere_parcours(repere: str) -> str:
    """
    @param repere - forme courte, qui signe aussi les écritures du cahier
    @returns un autre repère : la base seule ne permet pas de relier un parcours à un cahier
    """
    return _condenser("appareil-parcours", repere).hex()[:16]


def cle_appelant(scope: Scope) -> str | None:
    """
    Désigne l'appelant par son appareil vérifié, sinon par son adresse.

    À utiliser après ControleAppareil, seul à savoir si le numéro est vrai.

    @returns None pour la création d'un appareil, qui a sa propre limite
    """
    if chemin(scope) == CREATION:
        return None
    appareil = scope.get("state", {}).get("appareil")
    return f"appareil:{appareil}" if appareil else cle_adresse(scope)


def cle_creation(scope: Scope) -> str | None:
    """@returns l'adresse si la demande crée un appareil, sinon None"""
    return cle_adresse(scope) if chemin(scope) == CREATION else None


class ControleAppareil:
    """
    Refuse un numéro d'appareil faux avant de lire le contenu. Sans numéro, la demande passe.

    Le numéro sert à limiter et à suivre, jamais à autoriser : il peut être copié.
    """

    def __init__(self, app: ASGIApp) -> None:
        """@param app - application à protéger"""
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Transmet la demande, ou répond 401 INVALID_DEVICE_ID."""
        # La création reste ouverte : l'application doit pouvoir remplacer un numéro devenu faux
        if scope["type"] != "http" or chemin(scope) in (*CHEMINS_LIBRES, CREATION):
            await self.app(scope, receive, send)
            return

        recus = [valeur.decode("latin-1") for nom, valeur in scope["headers"] if nom == ENTETE]
        if recus:
            # Deux numéros laisseraient un doute sur l'appareil
            if len(recus) > 1 or not numero_valide(recus[0]):
                refus = JSONResponse({"detail": get_error_response(ErrorCode.INVALID_DEVICE_ID)}, status_code=401)
                await refus(scope, receive, send)
                return
            repere = forme_courte(recus[0])
            appareil_courant.set(repere)
            scope.setdefault("state", {})["appareil"] = repere

        await self.app(scope, receive, send)
