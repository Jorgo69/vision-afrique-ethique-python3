"""
Exécute les calculs lourds hors de la boucle d'événements (E-005).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:26
@ Description: Fonction hors_boucle, avec un nombre de calculs simultanés limité
"""
import asyncio
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import partial

from core.config import settings

# Fils dédiés et peu nombreux : un calcul utilise déjà plusieurs cœurs, en lancer
# beaucoup à la fois ralentirait tout le monde. Les autres demandes attendent leur tour.
_EXECUTEUR = ThreadPoolExecutor(max_workers=settings.ANALYSES_SIMULTANEES, thread_name_prefix="analyse")


async def hors_boucle[**P, R](fonction: Callable[P, R], *args: P.args, **kwargs: P.kwargs) -> R:
    """
    Lance une fonction bloquante sans empêcher l'API de répondre aux autres.

    @param fonction - calcul long, comme une analyse d'image ou un hachage
    @param args - arguments de la fonction
    @param kwargs - arguments nommés de la fonction
    @returns le résultat de la fonction
    @throws toute erreur levée par la fonction, inchangée
    """
    return await asyncio.get_running_loop().run_in_executor(_EXECUTEUR, partial(fonction, *args, **kwargs))
