"""
Cahier utilisé par les tests comme le ferait une application.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:47
@ Description: Demandes signées, ventes justes, lecture des erreurs
"""
import datetime as dt
from itertools import count
from typing import Any
from zoneinfo import ZoneInfo

from httpx import AsyncClient, Response

AUJOURD_HUI = dt.datetime.now(ZoneInfo("Africa/Porto-Novo")).date().isoformat()
_numeros = count()


class Cahier:
    """Cahier ouvert avec sa clé, tel qu'une application s'en sert."""

    def __init__(self, client: AsyncClient, id_: str, cle: str) -> None:
        """@param client - client HTTP"""
        self.client, self.id, self.cle = client, id_, cle

    async def lire(self, suite: str, **options: Any) -> Response:
        """Demande qui ne change rien."""
        return await self.client.get(f"/cahiers/{self.id}{suite}", headers={"Authorization": f"Bearer {self.cle}"}, **options)

    async def agir(self, methode: str, suite: str, corps: Any = None, cle: str | None = None) -> Response:
        """Demande qui change le cahier, avec une Idempotency-Key neuve sauf si elle est donnée."""
        entetes = {"Authorization": f"Bearer {self.cle}", "Idempotency-Key": cle or f"action-{next(_numeros):06d}"}
        return await self.client.request(methode, f"/cahiers/{self.id}{suite}", json=corps, headers=entetes)

    async def saisir(self, *lignes: dict[str, Any], **page: Any) -> dict[str, Any]:
        """@returns la page saisie, avec ses constats"""
        reponse = await self.agir("POST", "/pages", {"lignes": list(lignes), **page})
        assert reponse.status_code == 201, reponse.text
        return dict(reponse.json())

    async def valider(self, page: dict[str, Any], accepter: bool = True) -> Response:
        """Valide une page, en acceptant tous les constats affichés ou aucun."""
        acceptes = [
            [{"raison": c["raison"], "champ": c["champ"]} for c in ligne["constats"] if accepter] for ligne in page["lignes"]
        ]
        accord = {"version": page["version"], "acceptes": acceptes, "raisons_page": page["raisons_page"] if accepter else []}
        return await self.agir("POST", f"/pages/{page['id']}/validation", accord)


def vente(**champs: Any) -> dict[str, Any]:
    """@returns une vente juste, sauf les champs changés"""
    base = {"type": "vente", "date": AUJOURD_HUI, "client": "Awa", "article": "riz", "quantite": "2", "prix": 15000,
            "total": 30000, "paye": 20000, "reste": 10000}
    return base | champs


def erreur(reponse: Response) -> tuple[int, str]:
    """@returns le statut et le code"""
    return reponse.status_code, reponse.json()["detail"]["error"]["code"]
