"""
Ce que font toutes les routes qui changent un cahier : vérifier la clé, agir une seule fois.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:24
@ Description: Autorisation, idempotence et action dans la même transaction

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:52
"""
import datetime as dt
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import Depends, Path, Request, Response
from pydantic import BaseModel
from sqlalchemy import Connection

from api.dependances import cle_du_cahier, cle_idempotence
from cahier.domaine.validation import Signature
from cahier.stockage import acces
from cahier.stockage.base import ecrire, lire
from cahier.stockage.idempotence import Reponse, deja_donnee, une_fois
from core.config import settings

type CahierId = Annotated[str, Path(max_length=64, description="Identifiant reçu à la création")]
type Cle = Annotated[str, Depends(cle_du_cahier)]


def maintenant() -> dt.datetime:
    """@returns l'heure du serveur, dans le fuseau du commerçant. Jamais celle du téléphone (F-04)"""
    return dt.datetime.now(ZoneInfo(settings.FUSEAU))


@dataclass(frozen=True, slots=True)
class Ecrivain:
    """Demande qui change un cahier, pas encore autorisée."""

    cahier_id: str
    cle: str
    idempotence: str
    # Ce qui est demandé, sans le contenu
    action: str
    auteur: str

    def signature(self) -> Signature:
        """@returns qui agit, et quand"""
        return Signature(self.auteur, maintenant())

    def deja(self, demande: BaseModel) -> Response | None:
        """
        Cherche la réponse déjà donnée à cette demande, avant un long calcul.

        @param demande - contenu reçu
        @returns la même réponse, ou None si l'action reste à faire
        @throws AccesRefuse si la clé n'ouvre pas ce cahier
        """
        with lire() as connexion:
            acces.autoriser(connexion, self.cahier_id, self.cle)
            reponse = deja_donnee(connexion, self.cahier_id, self.idempotence, self._texte(demande))
        return _en_http(reponse, True) if reponse else None

    def _texte(self, demande: BaseModel | None) -> bytes:
        """@returns tout ce qui distingue cette demande d'une autre"""
        return f"{self.action}\n{demande.model_dump_json() if demande else ''}".encode()

    def une_fois(
        self, demande: BaseModel | None, agir: Callable[[Connection], BaseModel | None], statut: int = 200
    ) -> Response:
        """
        Agit, ou renvoie la réponse déjà donnée à la même demande.

        @param demande - contenu reçu, pour reconnaître une clé réutilisée
        @param agir - action à faire dans la transaction, une fois la clé du cahier vérifiée
        @param statut - statut HTTP en cas de réussite
        @returns la réponse, marquée `Idempotent-Replayed` si elle avait déjà été donnée
        """
        with ecrire() as connexion:
            acces.autoriser(connexion, self.cahier_id, self.cle)

            def repondre() -> Reponse:
                """Joue l'action et écrit sa réponse."""
                resultat = agir(connexion)
                return Reponse(statut, "" if resultat is None else resultat.model_dump_json())

            reponse, deja = une_fois(connexion, self.cahier_id, self.idempotence, self._texte(demande), repondre)
        return _en_http(reponse, deja)


def _en_http(reponse: Reponse, deja: bool) -> Response:
    """@returns la réponse, marquée si elle avait déjà été donnée"""
    entetes = {"Cache-Control": "no-store"} | ({"Idempotent-Replayed": "true"} if deja else {})
    return Response(reponse.corps, reponse.statut, entetes, "application/json" if reponse.corps else None)


def ecrivain(
    request: Request, cahier_id: CahierId, cle: Cle, idempotence: Annotated[str, Depends(cle_idempotence)]
) -> Ecrivain:
    """@returns de quoi agir sur le cahier. La clé est vérifiée plus tard, dans la même transaction que l'action"""
    # L'appareil n'est qu'un repère : il peut manquer, et ne donne aucun droit
    appareil = request.scope.get("state", {}).get("appareil")
    auteur = f"appareil:{appareil}" if appareil else "appareil inconnu"
    return Ecrivain(cahier_id, cle, idempotence, f"{request.method} {request.url.path}", auteur)


type Ecriture = Annotated[Ecrivain, Depends(ecrivain)]
