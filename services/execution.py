"""
Exécute les calculs lourds hors de la boucle d'événements (E-005).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:26
@ Description: Fonction hors_boucle, avec un nombre de calculs simultanés limité

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 23:34
"""
import asyncio
from collections import Counter
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from contextvars import copy_context
from functools import partial

from core.config import settings

# Fils dédiés et peu nombreux : un calcul utilise déjà plusieurs cœurs, en lancer
# beaucoup à la fois ralentirait tout le monde. Les autres demandes attendent leur tour.
_EXECUTEUR = ThreadPoolExecutor(max_workers=settings.ANALYSES_SIMULTANEES, thread_name_prefix="analyse")

# Demandes acceptées en même temps : celles en cours et celles qui attendent leur tour
_PLACES = settings.ANALYSES_SIMULTANEES + settings.ANALYSES_EN_ATTENTE
# Modifiés uniquement depuis la boucle d'événements, donc jamais par deux fils à la fois
_prises = 0
_par_cle: Counter[str] = Counter()


class FilePleine(RuntimeError):
    """Trop de demandes attendent déjà une analyse, au total ou pour cet appelant."""


def places_prises() -> int:
    """@returns le nombre de demandes en cours ou en attente"""
    return _prises


@contextmanager
def place_d_analyse(appelant: str, adresse: str) -> Iterator[None]:
    """
    Garde une place pour toute la durée d'une demande, et la rend dans tous les cas.

    Une seule place par demande, et non par calcul : une demande acceptée va toujours au bout.

    @param appelant - appareil, ou adresse sans numéro d'appareil
    @param adresse - adresse réseau, qui limite l'ensemble de ses appareils
    @throws FilePleine si la file est pleine, ou si l'un des deux a déjà sa part
    """
    global _prises
    # Des noms différents : sans numéro d'appareil, l'appelant est aussi l'adresse
    parts = {
        f"appelant {appelant}": settings.PLACES_PAR_APPELANT,
        f"total {adresse}": settings.PLACES_PAR_ADRESSE,
    }
    if _prises >= _PLACES or any(_par_cle[cle] >= part for cle, part in parts.items()):
        raise FilePleine
    _prises += 1
    _par_cle.update(parts.keys())
    try:
        yield
    finally:
        _prises -= 1
        _par_cle.subtract(parts.keys())
        # Oublier les appelants partis, sinon la liste grandit sans fin
        for cle in parts:
            if not _par_cle[cle]:
                del _par_cle[cle]


async def hors_boucle[**P, R](fonction: Callable[P, R], *args: P.args, **kwargs: P.kwargs) -> R:
    """
    Lance une fonction bloquante sans empêcher l'API de répondre aux autres.

    @param fonction - calcul long, comme une analyse d'image ou un hachage
    @param args - arguments de la fonction
    @param kwargs - arguments nommés de la fonction
    @returns le résultat de la fonction
    @throws toute erreur levée par la fonction, inchangée
    """
    # Copier le contexte : sinon le numéro de la demande se perd en changeant de fil
    contexte = copy_context()
    calcul = partial(fonction, *args, **kwargs)
    return await asyncio.get_running_loop().run_in_executor(_EXECUTEUR, lambda: contexte.run(calcul))
