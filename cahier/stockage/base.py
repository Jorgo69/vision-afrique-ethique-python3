"""
Connexion à la base SQLite et réglages de sécurité.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:12
@ Description: Transactions de lecture et d'écriture, création et mise à jour des tables
"""
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, Engine, create_engine, event

from core.config import settings

MIGRATIONS = Path(__file__).parents[2] / "migrations"
# Temps d'attente quand une autre demande écrit déjà, en millisecondes
ATTENTE = 5000

_moteurs: dict[str, Engine] = {}


def _regler(connexion: sqlite3.Connection, _: object) -> None:
    """Prépare chaque nouvelle connexion : SQLite n'active presque rien par défaut."""
    # Laisser SQLAlchemy ouvrir les transactions lui-même, voir _commencer
    connexion.isolation_level = None
    connexion.execute(f"PRAGMA busy_timeout = {ATTENTE}")
    # Une écriture ne peut pas appartenir à un cahier qui n'existe pas
    connexion.execute("PRAGMA foreign_keys = ON")
    # Les lectures continuent pendant une écriture
    connexion.execute("PRAGMA journal_mode = WAL")
    # Une vente acceptée doit survivre à une coupure de courant
    connexion.execute("PRAGMA synchronous = FULL")
    # Efface vraiment les données d'un cahier supprimé, au lieu de libérer seulement leur place
    connexion.execute("PRAGMA secure_delete = ON")


def _commencer(connexion: Connection) -> None:
    """Prend le verrou d'écriture dès le début : deux demandes ne peuvent pas lire le même état puis écrire."""
    ecriture = connexion.get_execution_options().get("ecriture", False)
    connexion.exec_driver_sql("BEGIN IMMEDIATE" if ecriture else "BEGIN")


def moteur() -> Engine:
    """@returns la base configurée, ouverte une seule fois par fichier"""
    fichier = settings.BASE_DONNEES
    if fichier not in _moteurs:
        # Le dossier n'est lisible que par le compte qui lance l'API : il contient des noms et des dettes
        Path(fichier).parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        nouveau = create_engine(f"sqlite:///{fichier}")
        event.listen(nouveau, "connect", _regler)
        event.listen(nouveau, "begin", _commencer)
        _moteurs[fichier] = nouveau
    return _moteurs[fichier]


@contextmanager
def lire() -> Iterator[Connection]:
    """@returns une connexion qui voit la base telle qu'elle est au début, sans bloquer personne"""
    with moteur().begin() as connexion:
        yield connexion


@contextmanager
def ecrire() -> Iterator[Connection]:
    """@returns une connexion dont tout est enregistré à la fin, ou rien en cas d'erreur"""
    with moteur().execution_options(ecriture=True).begin() as connexion:
        yield connexion


def preparer() -> None:
    """
    Crée les tables, ou les met à jour. À appeler au démarrage.

    @throws Exception si la base est illisible ou plus récente que le code : mieux vaut ne pas démarrer
    """
    configuration = Config()
    configuration.set_main_option("script_location", str(MIGRATIONS))
    with ecrire() as connexion:
        configuration.attributes["connexion"] = connexion
        command.upgrade(configuration, "head")
    Path(settings.BASE_DONNEES).chmod(0o600)
