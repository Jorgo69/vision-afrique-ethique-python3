"""
Journal enregistré : ajout seul, falsifications révélées, tout ou rien (T-05).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:12
@ Description: Attaques directes sur le fichier SQLite
"""
import datetime as dt
import sqlite3
import stat
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import Connection, delete, insert, update

from cahier.domaine.journal import Journal
from cahier.domaine.ligne import Remboursement
from cahier.domaine.montant import Montant
from cahier.domaine.validation import LigneValidee, Signature
from cahier.stockage import base
from cahier.stockage.base import ecrire, lire, preparer
from cahier.stockage.journal import JournalFalsifie, Registre, ouvrir, prolonger, sceller
from cahier.stockage.tables import cahiers, ecritures
from core.config import settings
from tests.cahier.strategies import ENVOI

MOMENT = Signature("test", dt.datetime(2026, 12, 26, 12, tzinfo=dt.UTC))


@pytest.fixture
def fichier(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Base neuve, avec deux cahiers vides."""
    chemin = tmp_path / "donnees" / "cahiers.db"
    monkeypatch.setattr(settings, "BASE_DONNEES", str(chemin))
    preparer()
    with ecrire() as connexion:
        for nom in ("a", "b", "vide"):
            connexion.execute(insert(cahiers).values(id=nom, cree_le="2026-12-26", sceau=sceller(nom)))
    yield chemin
    base._moteurs.pop(str(chemin)).dispose()


def validee(francs: int) -> LigneValidee:
    """@returns un remboursement accepté"""
    return LigneValidee(Remboursement(date=ENVOI, client="Awa", montant=Montant(francs)), ENVOI, frozenset(), MOMENT)


def remplir(connexion: Connection, cahier: str, *sommes: int) -> Journal:
    """Ajoute une écriture par somme. @returns le journal obtenu"""
    registre = ouvrir(connexion, cahier)
    journal = registre.journal
    for francs in sommes:
        journal = journal.inscrire(validee(francs))
    prolonger(connexion, registre, journal)
    return journal


def directement(fichier: Path, *commandes: str) -> None:
    """Agit sur le fichier sans passer par l'API, comme quelqu'un qui l'aurait copié."""
    connexion = sqlite3.connect(fichier)
    try:
        connexion.execute("PRAGMA foreign_keys = ON")
        for commande in commandes:
            connexion.execute(commande)
        connexion.commit()
    finally:
        connexion.close()


def relu(cahier: str = "a") -> Journal:
    """@returns le journal, dans une nouvelle transaction"""
    with lire() as connexion:
        return ouvrir(connexion, cahier).journal


def test_enregistrer_puis_relire(fichier: Path) -> None:
    """Ajouts, annulation et correction reviennent identiques, même après réouverture."""
    with ecrire() as connexion:
        journal = remplir(connexion, "a", 100, 200, 300)
    with ecrire() as connexion:
        journal = journal.annuler(1, "doublon", MOMENT).corriger(2, validee(250), "erreur", MOMENT)
        prolonger(connexion, ouvrir(connexion, "a"), journal)
    base._moteurs.pop(str(fichier)).dispose()
    assert relu() == journal
    assert relu("b") == Journal()


def test_base_reservee_a_l_api(fichier: Path) -> None:
    """Le fichier et son dossier ne sont lisibles que par le compte de l'API."""
    assert stat.S_IMODE(fichier.stat().st_mode) == 0o600
    assert stat.S_IMODE(fichier.parent.stat().st_mode) == 0o700


def test_preparer_deux_fois(fichier: Path) -> None:
    """Un redémarrage garde tout."""
    with ecrire() as connexion:
        remplir(connexion, "a", 100)
    preparer()
    assert len(relu().ecritures) == 1


@pytest.mark.parametrize(
    "commande",
    [
        "UPDATE ecritures SET contenu = '{}'",
        "UPDATE ecritures SET numero = numero + 10",
        "DELETE FROM ecritures WHERE numero = 2",
        "DELETE FROM ecritures",
        "INSERT OR REPLACE INTO ecritures SELECT cahier_id, numero, '{}', empreinte FROM ecritures WHERE numero = 1",
        "REPLACE INTO ecritures SELECT cahier_id, numero, '{}', empreinte FROM ecritures WHERE numero = 2",
        "INSERT INTO ecritures VALUES ('a', 9, '{}', 'x')",
        "INSERT INTO ecritures VALUES ('inconnu', 1, '{}', 'x')",
        "INSERT OR REPLACE INTO cahiers SELECT * FROM cahiers WHERE id = 'a'",
        "UPDATE cahiers SET id = 'c' WHERE id = 'a'",
    ],
)
def test_modification_directe_refusee(fichier: Path, commande: str) -> None:
    """La base refuse elle-même, sans l'aide du code."""
    with ecrire() as connexion:
        journal = remplir(connexion, "a", 100, 200)
    with pytest.raises(sqlite3.IntegrityError):
        directement(fichier, commande)
    assert relu() == journal


SANS_BLOCAGE = ("DROP TRIGGER ecritures_non_modifiables", "DROP TRIGGER ecritures_non_effacables", "DROP TRIGGER ecritures_a_la_suite")


@pytest.mark.parametrize(
    "commande",
    [
        "UPDATE ecritures SET contenu = replace(contenu, '200', '900') WHERE numero = 2",
        "UPDATE ecritures SET contenu = replace(contenu, 'Awa', 'Bio') WHERE numero = 3",
        # Fin effacée : les empreintes restantes sont justes, seul le sceau le révèle
        "DELETE FROM ecritures WHERE numero = 3",
        "DELETE FROM ecritures",
        "DELETE FROM ecritures WHERE numero = 1",
        "INSERT INTO ecritures SELECT cahier_id, 4, contenu, empreinte FROM ecritures WHERE numero = 3",
        # Écritures d'un autre cahier, copiées telles quelles
        "UPDATE ecritures SET contenu = (SELECT e.contenu FROM ecritures e WHERE e.cahier_id = 'b'), "
        "empreinte = (SELECT e.empreinte FROM ecritures e WHERE e.cahier_id = 'b') WHERE cahier_id = 'a' AND numero = 1",
        "UPDATE cahiers SET sceau = (SELECT c.sceau FROM cahiers c WHERE c.id = 'b') WHERE id = 'a'",
        # Deux commandes : tout effacer, puis prendre le sceau d'un cahier vide
        "DELETE FROM ecritures WHERE cahier_id = 'a';"
        "UPDATE cahiers SET sceau = (SELECT c.sceau FROM cahiers c WHERE c.id = 'vide') WHERE id = 'a'",
    ],
)
def test_falsification_revelee(fichier: Path, commande: str) -> None:
    """Même une personne qui retire les blocages ne passe pas inaperçue."""
    with ecrire() as connexion:
        remplir(connexion, "a", 100, 200, 300)
        remplir(connexion, "b", 100)
    directement(fichier, *SANS_BLOCAGE, *commande.split(";"))
    with pytest.raises(JournalFalsifie):
        relu()


def test_ecriture_d_une_ancienne_copie(fichier: Path) -> None:
    """Une écriture authentique, tirée d'une ancienne copie du même cahier, ne se glisse pas dans l'actuel."""
    with ecrire() as connexion:
        remplir(connexion, "a", 900, 200)
        ancienne = connexion.execute(ecritures.select().where(ecritures.c.numero == 1)).one()
    directement(fichier, *SANS_BLOCAGE, "DELETE FROM ecritures")
    with ecrire() as connexion:
        connexion.execute(update(cahiers).where(cahiers.c.id == "a").values(sceau=sceller("a")))
        remplir(connexion, "a", 100, 200)
        connexion.execute(
            update(ecritures)
            .where(ecritures.c.numero == 1)
            .values(contenu=ancienne.contenu, empreinte=ancienne.empreinte)
        )
    with pytest.raises(JournalFalsifie):
        relu()


def test_version_inconnue_refusee(fichier: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Un ancien programme qui lit une base plus récente s'arrête, sans deviner."""
    with ecrire() as connexion:
        remplir(connexion, "a", 100)
    monkeypatch.setattr("cahier.stockage.conversion.VERSION", 2)
    with pytest.raises(JournalFalsifie):
        relu()


def test_registre_d_un_autre_cahier(fichier: Path) -> None:
    """Un registre ne prolonge que son propre cahier."""
    with ecrire() as connexion:
        remplir(connexion, "a", 100)
        registre = ouvrir(connexion, "b")
        assert registre == Registre("b", Journal(), "")
        prolonger(connexion, registre, registre.journal.inscrire(validee(5)))
    assert [len(relu(nom).ecritures) for nom in ("a", "b")] == [1, 1]


def test_tout_ou_rien(fichier: Path) -> None:
    """Une coupure au milieu d'une page ne laisse aucune ligne."""

    class Coupure(Exception):
        """Arrêt brutal."""

    with pytest.raises(Coupure), ecrire() as connexion:
        remplir(connexion, "a", 100, 200)
        raise Coupure
    assert relu() == Journal()


def test_journal_qui_ne_prolonge_pas_refuse(fichier: Path) -> None:
    """Un journal calculé à partir d'un ancien état n'écrase pas le nouveau."""
    ancien = relu()
    with ecrire() as connexion:
        journal = remplir(connexion, "a", 100)
    with pytest.raises(ValueError, match="ne prolonge pas"), ecrire() as connexion:
        prolonger(connexion, ouvrir(connexion, "a"), ancien.inscrire(validee(999)))
    assert relu() == journal


def test_supprimer_un_cahier_entier(fichier: Path) -> None:
    """Le cahier part avec ses écritures, l'autre reste, et les noms ne traînent pas dans le fichier."""
    with ecrire() as connexion:
        remplir(connexion, "a", 100, 200)
        remplir(connexion, "b", 300)
        connexion.execute(delete(cahiers).where(cahiers.c.id == "b"))
    assert len(relu().ecritures) == 2
    with ecrire() as connexion:
        connexion.execute(delete(cahiers).where(cahiers.c.id == "a"))
    with lire() as connexion:
        assert connexion.exec_driver_sql("SELECT count(*) FROM ecritures").scalar_one() == 0
        connexion.exec_driver_sql("SELECT 1")
    base._moteurs[str(fichier)].dispose()
    directement(fichier, "PRAGMA wal_checkpoint(TRUNCATE)")
    assert b"Awa" not in fichier.read_bytes()
