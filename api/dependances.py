"""
Vérifications communes à plusieurs routes.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 23:34
@ Description: Place dans la file d'attente, clé du cahier, clé d'idempotence, limites par route

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 11:15
"""
import re
from collections.abc import AsyncIterator, Callable
from secrets import compare_digest
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from core.config import settings
from core.errors import ErrorCode, get_error_response
from services.appareil import cle_appelant
from services.debit import Debit, cle_adresse
from services.execution import FilePleine, place_d_analyse

# Délai conseillé quand la file est pleine : le temps qu'une dizaine d'analyses se terminent
ATTENTE_FILE_PLEINE = 10


async def reserver_place(request: Request) -> AsyncIterator[None]:
    """
    Garde une place dans la file jusqu'à la fin de la demande.

    @param request - demande en cours, qui dit de quel appareil et de quelle adresse elle vient
    @throws HTTPException 503 SERVER_BUSY si la file est pleine ou si l'appelant a déjà sa part
    """
    adresse = cle_adresse(request.scope)
    try:
        with place_d_analyse(cle_appelant(request.scope) or adresse, adresse):
            yield
    except FilePleine as e:
        raise HTTPException(
            status_code=503,
            detail=get_error_response(ErrorCode.SERVER_BUSY),
            headers={"Retry-After": str(ATTENTE_FILE_PLEINE)},
        ) from e


# auto_error=False : garder notre format d'erreur. Fait apparaître le bouton « Authorize » de la documentation
_PORTEUR = HTTPBearer(auto_error=False, description="Clé reçue à la création du cahier")
_IDEMPOTENCE = re.compile(r"[A-Za-z0-9_-]{8,128}")


def cle_du_cahier(porteur: Annotated[HTTPAuthorizationCredentials | None, Depends(_PORTEUR)]) -> str:
    """
    @returns la clé reçue, pas encore vérifiée
    @throws HTTPException 401 ACCESS_KEY_REQUIRED si elle manque
    """
    if porteur is None or not porteur.credentials:
        raise HTTPException(
            status_code=401,
            detail=get_error_response(ErrorCode.ACCESS_KEY_REQUIRED),
            headers={"WWW-Authenticate": "Bearer"},
        )
    return porteur.credentials


_ACCES_VISAGE = HTTPBearer(auto_error=False, scheme_name="AccesVisage", description="Clé d'accès aux routes du visage")


def acces_visage(porteur: Annotated[HTTPAuthorizationCredentials | None, Depends(_ACCES_VISAGE)]) -> None:
    """
    Laisse passer un client qui a une clé d'accès. Sans clé configurée, tout passe (développement).

    @throws HTTPException 401 FACE_ACCESS_DENIED si la clé manque ou n'est pas la bonne
    """
    cles = settings.acces_visage()
    recue = porteur.credentials.encode() if porteur else b""
    # Comparer avec toutes, en temps constant : la durée ne dit pas laquelle est presque bonne
    if cles and not any([compare_digest(recue, cle.encode()) for cle in cles]):
        raise HTTPException(
            status_code=401,
            detail=get_error_response(ErrorCode.FACE_ACCESS_DENIED),
            headers={"WWW-Authenticate": "Bearer"},
        )


def cle_idempotence(
    idempotency_key: Annotated[str | None, Header(description="Identifiant neuf pour chaque action")] = None,
) -> str:
    """
    @returns l'identifiant de l'action
    @throws HTTPException 400 IDEMPOTENCY_KEY_REQUIRED : sans lui, un renvoi compterait deux fois
    """
    if idempotency_key is None or not _IDEMPOTENCE.fullmatch(idempotency_key):
        raise HTTPException(400, get_error_response(ErrorCode.IDEMPOTENCY_KEY_REQUIRED))
    return idempotency_key


def limiter(debit: Debit) -> Callable[[Request], None]:
    """
    Fabrique une limite propre à une route, en plus des limites générales.

    @param debit - compteur, par adresse réseau : un appareil neuf ne remet pas le compte à zéro
    """

    def compter(request: Request) -> None:
        """@throws HTTPException 429 TOO_MANY_REQUESTS avec le délai à attendre"""
        attente = debit.attente(cle_adresse(request.scope))
        if attente is not None:
            raise HTTPException(
                status_code=429,
                detail=get_error_response(ErrorCode.TOO_MANY_REQUESTS),
                headers={"Retry-After": str(attente)},
            )

    return compter
