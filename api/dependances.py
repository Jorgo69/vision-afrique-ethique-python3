"""
Vérifications communes à plusieurs routes.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 23:34
@ Description: Réservation d'une place dans la file d'attente des analyses
"""
from collections.abc import AsyncIterator

from fastapi import HTTPException, Request

from core.errors import ErrorCode, get_error_response
from services.appareil import cle_appelant
from services.debit import cle_adresse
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
