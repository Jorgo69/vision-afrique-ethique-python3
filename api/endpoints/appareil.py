"""
Route de création d'un numéro d'appareil.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 23:28
@ Description: POST /appareils, appelée une fois par l'application
"""
from fastapi import APIRouter, Response

from core.logger import appareil_courant
from core.models import DeviceResponse
from services.appareil import CREATION, creer_numero, forme_courte

router = APIRouter(tags=["Appareils"])


@router.post(
    CREATION,
    response_model=DeviceResponse,
    status_code=201,
    summary="Crée un numéro d'appareil"
)
async def creer_appareil(response: Response) -> DeviceResponse:
    """
    Donne un numéro à une application, à son premier lancement.

    L'application le garde, puis l'envoie dans l'en-tête `X-Device-ID` à chaque appel.
    En cas de réponse 401 `INVALID_DEVICE_ID`, elle en demande un nouveau.

    **Ce numéro n'est pas un mot de passe** : il ne donne accès à rien.
    """
    numero = creer_numero()
    # Le parcours de l'appareil commence ici dans les journaux
    appareil_courant.set(forme_courte(numero))
    # Une copie resservie par un intermédiaire donnerait le même numéro à deux appareils
    response.headers["Cache-Control"] = "no-store"
    return DeviceResponse(device_id=numero)
