"""
Propose un client déjà connu quand le nom lu est presque le même.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:46
@ Description: Jamais appliqué : « Awa » et « Hawa » peuvent être deux personnes (D-025)
"""
from collections.abc import Iterable

from cahier.domaine.journal import cle_client

# Trois lettres ou moins : une seule différence change déjà de personne
LONGUEUR_MIN = 4


def nom_proche(nom: str, connus: Iterable[str]) -> str | None:
    """
    @param nom - nom lu ou saisi
    @param connus - noms des clients déjà dans les comptes
    @returns le seul client connu à une lettre près, ou None s'il n'y en a pas ou s'il y en a plusieurs

    post: __return__ is None or cle_client(__return__) != cle_client(nom)
    """
    cle = cle_client(nom)
    # Plusieurs façons d'écrire le même nom comptent pour un seul client : la dernière est proposée
    par_cle = {cle_client(connu): connu for connu in connus}
    if len(cle) < LONGUEUR_MIN or cle in par_cle:
        return None
    proches = [connu for autre, connu in par_cle.items() if len(autre) >= LONGUEUR_MIN and _a_une_lettre(cle, autre)]
    return proches[0] if len(proches) == 1 else None


def _a_une_lettre(a: str, b: str) -> bool:
    """@returns True si une seule lettre ajoutée, retirée ou remplacée passe de l'un à l'autre"""
    if abs(len(a) - len(b)) > 1 or a == b:
        return False
    debut = next((i for i, (x, y) in enumerate(zip(a, b, strict=False)) if x != y), min(len(a), len(b)))
    # Après la première différence, tout doit être pareil
    return a[debut + 1 :] == b[debut + 1 :] or a[debut + 1 :] == b[debut:] or a[debut:] == b[debut + 1 :]
