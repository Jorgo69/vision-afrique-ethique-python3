"""
Repère une page déjà entrée dans les comptes (F-02).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:46
@ Description: Compare le contenu, pas l'image : une page rephotographiée ou saisie deux fois donne les mêmes ventes
"""
import datetime as dt
from collections import defaultdict
from collections.abc import Iterable

from cahier.domaine.journal import cle_client
from cahier.domaine.ligne import Ligne, Remboursement
from cahier.domaine.montant import Montant

type _Cle = tuple[str, str | None, int]


def _cle(ligne: Ligne) -> _Cle | None:
    """@returns ce qui reste pareil d'une lecture à l'autre, ou None si la somme manque"""
    remboursement = isinstance(ligne, Remboursement)
    somme = ligne.montant if isinstance(ligne, Remboursement) else ligne.total
    if not isinstance(somme, Montant):
        return None
    client = cle_client(ligne.client) if isinstance(ligne.client, str) else None
    return "remboursement" if remboursement else "vente", client, somme.francs


def deja_saisie(nouvelles: Iterable[Ligne], actives: Iterable[Ligne]) -> bool:
    """
    Dit si une page ressemble trop à ce qui est déjà dans les comptes.

    Au moins la moitié des lignes doivent s'y retrouver : même client, même somme, et même date si les
    deux sont lues. Une seule ligne retrouvée ne suffit que si sa date est la même.

    @param nouvelles - lignes de la page à valider
    @param actives - lignes qui comptent déjà
    @returns True s'il faut demander l'accord du commerçant
    """
    connues: defaultdict[_Cle, list[object]] = defaultdict(list)
    for ligne in actives:
        if cle := _cle(ligne):
            connues[cle].append(ligne.date)

    comparees = retrouvees = 0
    meme_jour = False
    for ligne in nouvelles:
        cle = _cle(ligne)
        if cle is None:
            continue
        comparees += 1
        dates = connues.get(cle, [])
        # La même date d'abord : une date manquante ne doit pas prendre sa place
        trouvee = ligne.date if ligne.date in dates else _compatible(ligne.date, dates)
        if trouvee is None:
            continue
        # Une écriture ne sert qu'une fois : deux pains vendus aujourd'hui ne sont pas un pain vendu deux fois
        dates.remove(trouvee)
        retrouvees += 1
        meme_jour |= isinstance(ligne.date, dt.date) and trouvee == ligne.date
    return 2 * retrouvees >= comparees and (retrouvees >= 2 or meme_jour)


def _compatible(date: object, dates: Iterable[object]) -> object | None:
    """@returns une date qui ne contredit pas celle-ci, ou None"""
    return next((autre for autre in dates if not (isinstance(date, dt.date) and isinstance(autre, dt.date))), None)
