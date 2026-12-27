"""
Traduit les refus du cahier en réponses HTTP, pour toutes ses routes.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:19
@ Description: Accès, idempotence, journal falsifié, base occupée

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:52
"""
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from api.conversion_cahier import constats_montres
from cahier.domaine.coherence import Constat
from cahier.domaine.journal import JournalInvalide
from cahier.domaine.page import RaisonPage
from cahier.domaine.quantite import QuantiteInvalide
from cahier.domaine.validation import ValidationRefusee
from cahier.service import CahierPlein, LigneRefusee
from cahier.stockage.acces import AccesRefuse
from cahier.stockage.idempotence import CleReutilisee
from cahier.stockage.journal import JournalFalsifie
from cahier.stockage.pages import PageChangee, PageDejaValidee, PageIntrouvable, TropDeBrouillons
from cahier.stockage.photos import PhotoDejaEnvoyee
from core.errors import ErrorCode, get_error_response
from core.logger import setup_logger

logger = setup_logger(__name__)

type Traducteur = Callable[[Request, Exception], Awaitable[JSONResponse]]


def _reponse(statut: int, code: ErrorCode, entetes: dict[str, str] | None = None) -> JSONResponse:
    """@returns une erreur au format standard, jamais gardée par un intermédiaire"""
    return JSONResponse(
        {"detail": get_error_response(code)}, statut, {"Cache-Control": "no-store"} | (entetes or {})
    )


def _toujours(statut: int, code: ErrorCode) -> Traducteur:
    """Fabrique un traducteur qui ne dépend pas du détail de l'erreur."""

    async def traduire(_: Request, __: Exception) -> JSONResponse:
        """@returns la réponse prévue pour ce refus"""
        return _reponse(statut, code)

    return traduire


async def _falsifie(_: Request, erreur: Exception) -> JSONResponse:
    """Refuse de montrer des comptes douteux, et prévient l'exploitant."""
    logger.critical("Journal de cahier falsifié", exc_info=erreur)
    return _reponse(500, ErrorCode.JOURNAL_TAMPERED)


async def _base_occupee(_: Request, erreur: Exception) -> JSONResponse:
    """Demande de réessayer si la base est restée verrouillée trop longtemps, sinon signale la panne."""
    logger.error("Base des cahiers indisponible", exc_info=erreur)
    if "locked" in str(erreur):
        return _reponse(503, ErrorCode.SERVER_BUSY, {"Retry-After": "5"})
    return _reponse(500, ErrorCode.INTERNAL_ERROR)


def _refus(constats: frozenset[Constat], raisons: frozenset[RaisonPage], ligne: int | None) -> JSONResponse:
    """@returns ce qui empêche la validation, pour que l'application le montre au bon endroit"""
    detail = get_error_response(ErrorCode.VALIDATION_REFUSED)
    detail["error"] |= {
        "ligne": ligne,
        "constats": [constat.model_dump(mode="json") for constat in constats_montres(constats)],
        "raisons_page": sorted(raison.value for raison in raisons),
    }
    return JSONResponse({"detail": detail}, 422, {"Cache-Control": "no-store"})


async def _ligne_refusee(_: Request, erreur: Exception) -> JSONResponse:
    """Donne la place de la ligne et ses constats."""
    cause = erreur.cause if isinstance(erreur, LigneRefusee) else ValidationRefusee("")
    return _refus(cause.constats, cause.raisons_page, erreur.rang if isinstance(erreur, LigneRefusee) else None)


async def _validation_refusee(_: Request, erreur: Exception) -> JSONResponse:
    """Donne ce qui ne va pas dans la page entière, ou dans une correction."""
    cause = erreur if isinstance(erreur, ValidationRefusee) else ValidationRefusee("")
    return _refus(cause.constats, cause.raisons_page, None)


async def _photo_deja_envoyee(_: Request, erreur: Exception) -> JSONResponse:
    """Donne la page que cette photo a déjà créée."""
    detail = get_error_response(ErrorCode.PHOTO_ALREADY_SENT)
    detail["error"]["page"] = erreur.page_id if isinstance(erreur, PhotoDejaEnvoyee) else None
    return JSONResponse({"detail": detail}, 409, {"Cache-Control": "no-store"})


async def _quantite_invalide(_: Request, __: Exception) -> JSONResponse:
    """Même forme que les autres erreurs de saisie de FastAPI."""
    detail = [{"type": "quantite", "loc": ["body", "quantite"], "msg": "Quantité nulle ou démesurée"}]
    return JSONResponse({"detail": detail}, 422)


def brancher(app: FastAPI) -> None:
    """Associe chaque refus du cahier à sa réponse."""
    # 404 dans les deux cas : un curieux n'apprend pas quels cahiers existent
    app.add_exception_handler(AccesRefuse, _toujours(404, ErrorCode.NOTEBOOK_NOT_FOUND))
    app.add_exception_handler(CleReutilisee, _toujours(422, ErrorCode.IDEMPOTENCY_KEY_REUSED))
    app.add_exception_handler(JournalFalsifie, _falsifie)
    app.add_exception_handler(OperationalError, _base_occupee)
    app.add_exception_handler(LigneRefusee, _ligne_refusee)
    app.add_exception_handler(ValidationRefusee, _validation_refusee)
    app.add_exception_handler(PhotoDejaEnvoyee, _photo_deja_envoyee)
    app.add_exception_handler(QuantiteInvalide, _quantite_invalide)
    app.add_exception_handler(PageIntrouvable, _toujours(404, ErrorCode.PAGE_NOT_FOUND))
    app.add_exception_handler(PageChangee, _toujours(409, ErrorCode.PAGE_CHANGED))
    app.add_exception_handler(PageDejaValidee, _toujours(409, ErrorCode.PAGE_ALREADY_VALIDATED))
    app.add_exception_handler(TropDeBrouillons, _toujours(409, ErrorCode.TOO_MANY_DRAFTS))
    app.add_exception_handler(JournalInvalide, _toujours(409, ErrorCode.ENTRY_NOT_ACTIVE))
    app.add_exception_handler(CahierPlein, _toujours(409, ErrorCode.NOTEBOOK_FULL))
