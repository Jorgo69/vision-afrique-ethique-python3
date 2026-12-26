"""
Journaux de l'API : une ligne JSON par événement, avec le numéro de la demande (D-037).

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 23:28
"""
import json
import logging
import traceback
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

from core.config import settings

# Numéro de la demande en cours. Chaque demande a le sien, même quand plusieurs avancent en même temps.
numero_demande: ContextVar[str | None] = ContextVar("numero_demande", default=None)
# Forme courte du numéro d'appareil, jamais le numéro lui-même : un journal ne doit pas permettre de le copier
appareil_courant: ContextVar[str | None] = ContextVar("appareil_courant", default=None)


class FormatJson(logging.Formatter):
    """
    Écrit chaque événement sur une seule ligne JSON.

    JSON transforme les retours à la ligne en texte : un message reçu ne peut pas imiter une autre entrée.
    """

    def format(self, record: logging.LogRecord) -> str:
        """
        Met un événement en forme.

        @param record - événement, avec des champs libres dans extra={"champs": {...}}
        @returns une ligne JSON
        """
        ligne: dict[str, Any] = {
            "date": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "niveau": record.levelname,
            "source": record.name,
            "demande": numero_demande.get(),
            "appareil": appareil_courant.get(),
            "message": record.getMessage(),
            **getattr(record, "champs", {}),
        }
        if record.exc_info and record.exc_info[0]:
            ligne["erreur"] = record.exc_info[0].__name__
            # L'endroit de la panne, sans le texte de l'erreur : il peut contenir une donnée reçue
            ligne["lieu"] = [
                f"{etape.filename}:{etape.lineno} {etape.name}" for etape in traceback.extract_tb(record.exc_info[2])
            ]
        return json.dumps(ligne, ensure_ascii=False)


def setup_logger(name: str) -> logging.Logger:
    """
    Configure un logger pour l'application.

    @param name - nom du module qui écrit
    @returns le logger prêt à l'emploi
    """
    logger = logging.getLogger(name)

    # Niveau selon l'environnement
    level = logging.DEBUG if settings.ENVIRONMENT == "development" else logging.INFO
    logger.setLevel(level)

    handler = logging.StreamHandler()
    handler.setFormatter(FormatJson())
    logger.addHandler(handler)

    return logger
