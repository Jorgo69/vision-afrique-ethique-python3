"""
Une demande renvoyée donne la même réponse, sans refaire l'action.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:19
@ Description: Clé choisie par l'application, gardée 30 jours

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:52
"""
import hashlib
import time
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy import Connection, delete, insert, select

from cahier.stockage.tables import reponses

# Un téléphone peut rester longtemps sans réseau, puis renvoyer une vente ancienne
DUREE = 30 * 24 * 3600


class CleReutilisee(ValueError):
    """La même clé accompagne deux demandes différentes : l'application se trompe."""


@dataclass(frozen=True, slots=True)
class Reponse:
    """Réponse HTTP à garder telle quelle."""

    statut: int
    # JSON déjà écrit
    corps: str


def _maintenant() -> int:
    """@returns l'heure en secondes. À part, pour que les tests puissent la choisir"""
    return int(time.time())


def deja_donnee(connexion: Connection, cahier_id: str, cle: str, demande: bytes) -> Reponse | None:
    """
    Cherche la réponse déjà donnée, sans rien changer. Évite de refaire un long calcul pour rien.

    @returns la réponse, ou None si cette clé n'a pas encore servi
    @throws CleReutilisee si la clé a servi à une autre demande
    """
    deja = connexion.execute(
        select(reponses.c.demande, reponses.c.statut, reponses.c.corps).where(
            reponses.c.cahier_id == cahier_id, reponses.c.cle == cle
        )
    ).one_or_none()
    if deja is None:
        return None
    if deja.demande != hashlib.sha256(demande).hexdigest():
        raise CleReutilisee
    return Reponse(deja.statut, deja.corps)


def une_fois(
    connexion: Connection, cahier_id: str, cle: str, demande: bytes, action: Callable[[], Reponse]
) -> tuple[Reponse, bool]:
    """
    Fait l'action, ou rend la réponse déjà donnée à la même demande.

    L'action et sa réponse sont dans la même transaction : jamais l'une sans l'autre. Une action
    refusée ne laisse rien, donc la même clé peut resservir une fois l'erreur corrigée.

    @param connexion - transaction d'écriture, dont le verrou fait attendre une demande identique simultanée
    @param cahier_id - cahier déjà autorisé
    @param cle - valeur de l'en-tête Idempotency-Key
    @param demande - tout ce qui distingue cette demande d'une autre
    @param action - ce qu'il faut faire une seule fois
    @returns la réponse, et True si elle avait déjà été donnée
    @throws CleReutilisee si la clé a servi à une autre demande
    """
    limite = _maintenant() - DUREE
    connexion.execute(delete(reponses).where(reponses.c.cree_le < limite))

    deja = deja_donnee(connexion, cahier_id, cle, demande)
    if deja is not None:
        return deja, True

    reponse = action()
    connexion.execute(
        insert(reponses).values(
            cahier_id=cahier_id,
            cle=cle,
            demande=hashlib.sha256(demande).hexdigest(),
            statut=reponse.statut,
            corps=reponse.corps,
            cree_le=_maintenant(),
        )
    )
    return reponse, False
