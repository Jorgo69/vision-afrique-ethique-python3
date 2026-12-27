"""
Crée et vérifie les défis de la preuve de vie : des mouvements tirés au hasard.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 09:53
@ Description: Défi signé, court et à usage unique (D-050, D-052)
"""
import hashlib
import heapq
import hmac
import re
import secrets
import threading
import time
from dataclasses import dataclass

from core.errors import ErrorCode
from services.pose import Sens

# En secondes : assez pour quatre photos, trop court pour préparer une réponse sur mesure
DUREE = 90
# Au débit permis, une adresse n'en utilise que quelques centaines pendant la durée d'un défi
UTILISES_MAX = 100_000

_LETTRES = {"f": Sens.FACE, "g": Sens.GAUCHE, "d": Sens.DROITE}
# De face d'abord, jamais deux fois de suite le même, et toujours les deux côtés :
# une seule photo, ou une de face et une d'un seul côté, ne suffit donc jamais
_SUITES = ("fgfd", "fdfg", "fgdf", "fdgf", "fgdg", "fdgd")
# Nombre de photos à envoyer
NOMBRE_ORDRES = len(_SUITES[0])
_FORME = re.compile(r"(d1\.([A-Za-z0-9_-]{22})\.([fgd]{4})\.([0-9]{10}))\.([0-9a-f]{64})")

# Tirée à chaque démarrage : la liste des défis utilisés est alors vide, et les anciens défis
# doivent cesser de valoir en même temps. Une seule API à la fois, comme pour les compteurs de débit
_CLE = secrets.token_bytes(32)


class DefiRefuse(ValueError):
    """Défi inutilisable. Le code dit pourquoi ; dans tous les cas, il faut en demander un autre."""

    def __init__(self, code: ErrorCode) -> None:
        """@param code - raison à renvoyer à l'appelant"""
        super().__init__(code.value)
        self.code = code


@dataclass(frozen=True)
class Defi:
    """Défi à donner à l'application."""

    texte: str
    ordres: tuple[Sens, ...]


class DefisUtilises:
    """Retient les défis déjà utilisés, seulement jusqu'à leur expiration."""

    def __init__(self, maximum: int = UTILISES_MAX) -> None:
        """@param maximum - défis retenus au plus, pour que la mémoire ne grandisse pas sans fin"""
        self._maximum = maximum
        self._numeros: set[str] = set()
        # Le plus proche de sa fin est toujours en tête
        self._fins: list[tuple[float, str]] = []
        self._verrou = threading.Lock()

    def __len__(self) -> int:
        """@returns le nombre de défis retenus"""
        return len(self._numeros)

    def ajouter(self, numero: str, fin: float, maintenant: float) -> bool:
        """
        Marque un défi comme utilisé.

        @param numero - partie au hasard du défi
        @param fin - moment où il expire, donc où l'on peut l'oublier
        @returns False s'il était déjà utilisé
        @throws DefiRefuse si la liste est pleine : oublier un défi permettrait de le rejouer
        """
        # Vérifier et ajouter d'un seul geste : deux demandes simultanées ne passent pas toutes les deux
        with self._verrou:
            while self._fins and self._fins[0][0] < maintenant:
                self._numeros.discard(heapq.heappop(self._fins)[1])
            if numero in self._numeros:
                return False
            if len(self._numeros) >= self._maximum:
                raise DefiRefuse(ErrorCode.SERVER_BUSY)
            self._numeros.add(numero)
            heapq.heappush(self._fins, (fin, numero))
            return True


_UTILISES = DefisUtilises()


def _maintenant() -> float:
    """@returns l'heure en secondes. À part, pour que les tests puissent la choisir"""
    return time.time()


def _signer(base: str) -> str:
    """@returns la signature que seule cette API peut produire"""
    return hmac.new(_CLE, base.encode(), hashlib.sha256).hexdigest()


def creer_defi() -> Defi:
    """@returns quatre ordres au hasard et leur texte signé. Rien n'est retenu à ce stade"""
    suite = secrets.choice(_SUITES)
    base = f"d1.{secrets.token_urlsafe(16)}.{suite}.{int(_maintenant()) + DUREE}"
    return Defi(f"{base}.{_signer(base)}", _ordres(suite))


def _ordres(suite: str) -> tuple[Sens, ...]:
    """@returns les ordres écrits par ces lettres"""
    return tuple(_LETTRES[lettre] for lettre in suite)


def utiliser_defi(texte: str) -> tuple[Sens, ...]:
    """
    Vérifie un défi et l'utilise : il ne servira plus, même si la suite échoue.

    @param texte - valeur reçue, donc quelconque
    @returns les ordres que les photos doivent suivre
    @throws DefiRefuse s'il est faux, expiré ou déjà utilisé
    """
    # La forme d'abord : un texte énorme ne coûte alors aucun calcul
    parties = _FORME.fullmatch(texte)
    if not parties or not hmac.compare_digest(_signer(parties[1]), parties[5]):
        raise DefiRefuse(ErrorCode.INVALID_CHALLENGE)
    maintenant, fin = _maintenant(), int(parties[4])
    if maintenant > fin:
        raise DefiRefuse(ErrorCode.CHALLENGE_EXPIRED)
    if not _UTILISES.ajouter(parties[2], fin, maintenant):
        raise DefiRefuse(ErrorCode.CHALLENGE_ALREADY_USED)
    return _ordres(parties[3])
