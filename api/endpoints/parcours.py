"""
Écrans signalés par l'application, avec l'accord de l'utilisateur.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:34
@ Description: POST et DELETE /parcours
"""
from typing import Annotated

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field, StrictInt
from sqlalchemy.exc import SQLAlchemyError

from api.modeles_cahier import Entree
from core.logger import setup_logger
from parcours.evenements import Ecran, Evenement, Resultat
from parcours.observateur import appareil_suivi
from parcours.stockage import minute_actuelle, noter, oublier
from services.appareil import repere_parcours

logger = setup_logger(__name__)
router = APIRouter(prefix="/parcours", tags=["Parcours"])

SEMAINE = 7 * 24 * 3600


class EcranVu(Entree):
    """Un écran ouvert. Aucun texte libre."""

    ecran: Ecran
    il_y_a_s: Annotated[StrictInt, Field(ge=0, le=SEMAINE)] = Field(
        default=0, description="Secondes écoulées depuis. L'heure du téléphone n'est jamais utilisée"
    )
    duree_ms: Annotated[StrictInt, Field(ge=0, le=24 * 3600 * 1000)] | None = Field(
        default=None, description="Temps passé sur l'écran"
    )


class EcransVus(Entree):
    """Écrans vus depuis le dernier envoi, du plus ancien au plus récent."""

    ecrans: list[EcranVu] = Field(min_length=1, max_length=50)


class EcransGardes(BaseModel):
    """Résultat de l'envoi."""

    gardes: int = Field(description="0 sans accord, ou sans numéro d'appareil")


class ParcoursEfface(BaseModel):
    """Résultat de l'effacement."""

    effaces: int


@router.post("", summary="Signale les écrans ouverts")
def signaler(request: Request, vus: EcransVus) -> EcransGardes:
    """
    Aide à savoir où les gens s'arrêtent. **Rien n'est gardé sans l'en-tête `X-Suivi-Parcours: oui`.**

    À n'envoyer que si l'utilisateur a dit oui. Une panne du suivi répond `gardes: 0`, jamais une erreur.
    """
    appareil = appareil_suivi(request.scope)
    if appareil is None:
        return EcransGardes(gardes=0)
    minute = minute_actuelle()
    try:
        return EcransGardes(
            gardes=noter(
                [
                    Evenement(appareil, vu.ecran, Resultat.REUSSI, minute - vu.il_y_a_s // 60, vu.duree_ms)
                    for vu in vus.ecrans
                ]
            )
        )
    except SQLAlchemyError as e:
        logger.warning("Écrans non notés", extra={"champs": {"panne": type(e).__name__}})
        return EcransGardes(gardes=0)


@router.delete("", summary="Efface le parcours de cet appareil")
def effacer(request: Request) -> ParcoursEfface:
    """À appeler quand l'utilisateur change d'avis. Seul l'appareil qui porte le numéro `X-Device-ID` est effacé."""
    appareil = request.scope.get("state", {}).get("appareil")
    return ParcoursEfface(effaces=oublier(repere_parcours(appareil)) if appareil else 0)
