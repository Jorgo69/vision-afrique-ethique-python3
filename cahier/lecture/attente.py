"""
Lectures longues, faites une par une pendant que l'application attend.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 16:56
@ Description: En mémoire seulement : la photo n'est jamais écrite sur le disque (D-066)
"""
import secrets
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from enum import StrEnum

from cahier.lecture.llama import tout_arreter
from cahier.lecture.photo import Conseil
from core.errors import ErrorCode
from core.logger import setup_logger
from services.controle_image import ImageRefusee

logger = setup_logger(__name__)

# Une lecture dure deux à trois minutes : au-delà, mieux vaut dire non qu'une attente sans fin
ATTENTE_MAX = 5
# Le temps de revenir voir le résultat. La page, elle, reste dans le cahier
GARDE_SECONDES = 3_600


class Etat(StrEnum):
    """Où en est une lecture."""

    EN_ATTENTE = "en_attente"
    EN_COURS = "en_cours"
    TERMINEE = "terminee"
    ECHOUEE = "echouee"


class TropDeLectures(RuntimeError):
    """La file est pleine, ou ce cahier a déjà une lecture en route."""


@dataclass(slots=True)
class Suivie:
    """Lecture demandée par un cahier."""

    id: str
    cahier_id: str
    empreinte: str
    etat: Etat = Etat.EN_ATTENTE
    page: str | None = None
    conseils: tuple[Conseil, ...] = ()
    erreur: ErrorCode | None = None
    depuis: float = field(default_factory=time.monotonic)


class Lectures:
    """File des lectures. Un seul fil : deux modèles à la fois ne tiendraient pas en mémoire."""

    def __init__(self) -> None:
        """Prépare une file vide."""
        self._fil = ThreadPoolExecutor(1, "lecture-precise")
        self._verrou = threading.Lock()
        self._suivies: dict[str, Suivie] = {}

    def lancer(self, cahier_id: str, empreinte: str, lire: Callable[[], tuple[str, tuple[Conseil, ...]]]) -> Suivie:
        """
        Met une lecture dans la file, ou rend celle déjà en route pour la même photo.

        @param lire - lit la photo, garde la page, et rend son identifiant et les conseils
        @throws TropDeLectures si la file est pleine ou si ce cahier attend déjà une autre photo
        """
        with self._verrou:
            limite = time.monotonic() - GARDE_SECONDES
            actives = [s for s in self._suivies.values() if s.etat in (Etat.EN_ATTENTE, Etat.EN_COURS)]
            self._suivies = {s.id: s for s in self._suivies.values() if s in actives or s.depuis > limite}
            for active in actives:
                if active.cahier_id == cahier_id:
                    if active.empreinte == empreinte:
                        return active
                    raise TropDeLectures
            if len(actives) >= ATTENTE_MAX:
                raise TropDeLectures
            suivie = Suivie(secrets.token_urlsafe(12), cahier_id, empreinte)
            self._suivies[suivie.id] = suivie
        self._fil.submit(self._faire, suivie, lire)
        return suivie

    def trouver(self, cahier_id: str, lecture_id: str) -> Suivie | None:
        """@returns la lecture, ou None si elle est inconnue, trop ancienne ou d'un autre cahier"""
        suivie = self._suivies.get(lecture_id)
        return suivie if suivie and suivie.cahier_id == cahier_id else None

    def arreter(self) -> None:
        """Oublie la file et coupe la lecture en route. L'application renverra la photo."""
        self._fil.shutdown(wait=False, cancel_futures=True)
        tout_arreter()
        self._fil = ThreadPoolExecutor(1, "lecture-precise")
        self._suivies.clear()

    def _faire(self, suivie: Suivie, lire: Callable[[], tuple[str, tuple[Conseil, ...]]]) -> None:
        """Lit, et garde le résultat ou la raison du refus. Ne lève rien : personne n'écoute ce fil."""
        suivie.etat = Etat.EN_COURS
        try:
            suivie.page, suivie.conseils = lire()
            suivie.etat = Etat.TERMINEE
        except ImageRefusee as e:
            suivie.erreur, suivie.etat = e.code, Etat.ECHOUEE
        except Exception as e:  # noqa: BLE001 - une panne ne doit pas laisser l'application attendre sans fin
            # Le type seulement : le message pourrait contenir des données du cahier
            logger.error("Lecture en panne", extra={"champs": {"panne": type(e).__name__}})
            suivie.erreur, suivie.etat = ErrorCode.READING_FAILED, Etat.ECHOUEE
        finally:
            suivie.depuis = time.monotonic()


LECTURES = Lectures()
