"""
Sert la page du cahier, avec des en-têtes qui limitent ce qu'elle peut faire (T-15).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 11:04
@ Description: Fichiers de client/cahier, sous /application/

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 18:03
"""
from pathlib import Path

from starlette.datastructures import MutableHeaders
from starlette.staticfiles import StaticFiles
from starlette.types import Message, Receive, Scope, Send

from services.adresse import chemin

ADRESSE = "/application"
DOSSIER = Path(__file__).parents[1] / "client" / "cahier"

ENTETES = {
    # Un script glissé dans la page ne pourrait ni se lancer, ni envoyer la clé ailleurs
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
        "img-src 'self' blob: data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    # Revérifier à chaque ouverture : une page d'hier avec un script d'aujourd'hui ne marcherait pas
    "Cache-Control": "no-cache",
}


class PageDuCahier(StaticFiles):
    """Fichiers de la page, et rien d'autre."""

    def __init__(self) -> None:
        """@throws RuntimeError si le dossier manque : mieux vaut le savoir au démarrage"""
        super().__init__(directory=DOSSIER, html=True)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Ajoute les en-têtes de protection à chaque réponse."""

        async def envoyer(message: Message) -> None:
            """Complète le début de la réponse."""
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message).update(ENTETES)
            await send(message)

        await super().__call__(scope, receive, envoyer)


def est_la_page(scope: Scope) -> bool:
    """@returns True pour un fichier de la page, qui ne coûte aucun calcul"""
    return chemin(scope).startswith(f"{ADRESSE}/")
