"""
Ajoute et relit les écritures d'un cahier, et révèle toute falsification (M-06, F-03).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:12
@ Description: Empreintes enchaînées et sceau de fin
"""
import hashlib
import hmac
from dataclasses import dataclass

from sqlalchemy import Connection, insert, select, update

from cahier.domaine.journal import Journal, JournalInvalide
from cahier.stockage.conversion import ContenuIllisible, depuis_texte, en_texte
from cahier.stockage.tables import cahiers, ecritures
from core.config import settings

# Empreinte « précédente » de la toute première écriture
_DEBUT = ""


class JournalFalsifie(RuntimeError):
    """Le journal enregistré a été modifié hors de l'API, ou VISION_SECRET_PART1 a changé."""


def _condenser(usage: str, *parties: str) -> str:
    """
    Calcule un condensé que seule l'API peut produire.

    @param usage - rend les empreintes et les sceaux sans rapport entre eux
    @param parties - textes à lier. Leur longueur est comprise : « ab » et « c » ne valent pas « a » et « bc »
    """
    cle = hmac.digest(settings.VISION_SECRET_PART1.encode(), f"cahier-{usage}".encode(), hashlib.sha256)
    texte = "".join(f"{len(partie)}:{partie}" for partie in parties)
    return hmac.digest(cle, texte.encode(), hashlib.sha256).hex()


def _empreinte(cahier_id: str, numero: int, precedente: str, contenu: str) -> str:
    """@returns l'empreinte d'une écriture, qui dépend de toutes les précédentes et de son cahier"""
    return _condenser("ecriture", cahier_id, str(numero), precedente, contenu)


def sceller(cahier_id: str, nombre: int = 0, derniere: str = _DEBUT) -> str:
    """@returns la preuve que le journal s'arrête bien à cette écriture"""
    return _condenser("sceau", cahier_id, str(nombre), derniere)


@dataclass(frozen=True, slots=True)
class Registre:
    """Journal relu et vérifié, prêt à être prolongé dans la même transaction."""

    cahier_id: str
    journal: Journal
    # Empreinte de la dernière écriture, à laquelle la suivante sera liée
    derniere: str


def ouvrir(connexion: Connection, cahier_id: str) -> Registre:
    """
    Reconstruit le journal et vérifie chaque écriture.

    @param connexion - transaction en cours
    @param cahier_id - cahier existant
    @returns le journal, dont le domaine a rejoué toutes les règles
    @throws JournalFalsifie si une écriture a été changée, retirée, ajoutée ou déplacée
    """
    lignes = connexion.execute(
        select(ecritures.c.numero, ecritures.c.contenu, ecritures.c.empreinte)
        .where(ecritures.c.cahier_id == cahier_id)
        .order_by(ecritures.c.numero)
    ).all()
    precedente = _DEBUT
    lues = []
    try:
        for numero, contenu, empreinte in lignes:
            if not hmac.compare_digest(_empreinte(cahier_id, numero, precedente, contenu), empreinte):
                raise JournalFalsifie(f"Écriture {numero} modifiée")
            precedente = empreinte
            lues.append(depuis_texte(numero, contenu))
        journal = Journal(tuple(lues))
    except (ContenuIllisible, JournalInvalide) as e:
        raise JournalFalsifie("Journal impossible") from e

    # Les empreintes ne disent rien d'une fin supprimée : le sceau, si
    sceau = connexion.execute(select(cahiers.c.sceau).where(cahiers.c.id == cahier_id)).scalar_one()
    if not hmac.compare_digest(sceller(cahier_id, len(lues), precedente), sceau):
        raise JournalFalsifie("Fin du journal modifiée")
    return Registre(cahier_id, journal, precedente)


def prolonger(connexion: Connection, registre: Registre, nouveau: Journal) -> None:
    """
    Enregistre les écritures ajoutées par le domaine.

    @param connexion - transaction d'écriture dans laquelle `registre` a été ouvert, et pas une autre
    @param registre - journal vérifié
    @param nouveau - même journal, suivi des écritures à ajouter
    @throws ValueError si `nouveau` ne prolonge pas le registre
    """
    debut, precedente = len(registre.journal.ecritures), registre.derniere
    if nouveau.ecritures[:debut] != registre.journal.ecritures:
        raise ValueError("Le nouveau journal ne prolonge pas celui de la base")
    for ecriture in nouveau.ecritures[debut:]:
        contenu = en_texte(ecriture)
        precedente = _empreinte(registre.cahier_id, ecriture.numero, precedente, contenu)
        connexion.execute(
            insert(ecritures).values(
                cahier_id=registre.cahier_id, numero=ecriture.numero, contenu=contenu, empreinte=precedente
            )
        )
    connexion.execute(
        update(cahiers)
        .where(cahiers.c.id == registre.cahier_id)
        .values(sceau=sceller(registre.cahier_id, len(nouveau.ecritures), precedente))
    )
