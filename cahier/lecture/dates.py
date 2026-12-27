"""
Lit une date en début de ligne, comme « 27/12 » ou « lundi 27 décembre 2026 ».

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:41
@ Description: Date écrite en français, année déduite si elle manque
"""
import datetime as dt
import re

from cahier.domaine.ligne import Champ, Manque
from cahier.lecture.nombres import sans_accent

_MOIS = (
    "janvier janv jan", "fevrier fevr fev", "mars", "avril avr", "mai", "juin",
    "juillet juil", "aout", "septembre sept", "octobre oct", "novembre nov", "decembre dec",
)  # fmt: skip
MOIS = {nom: rang for rang, noms in enumerate(_MOIS, start=1) for nom in noms.split()}
_AVANT = r"^\W*(?:(?:le|du|date|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)\b\W*)*"
# Avec un point ou un tiret, l'année est exigée : « 2.5 riz » n'est pas le 2 mai
_CHIFFRES = re.compile(
    _AVANT + r"(?P<jour>\d{1,2})(?:\s?/\s?(?P<mois>\d{1,2})(?:\s?/\s?(?P<an>\d{4}|\d{2}))?"
    r"|(?P<sep>[.-])(?P<mois2>\d{1,2})(?P=sep)(?P<an2>\d{4}|\d{2}))(?![\w/])"
)
_LETTRES = re.compile(
    _AVANT + r"(?P<jour>\d{1,2})(?:er)?\s+(?P<mois>" + "|".join(sorted(MOIS, key=len, reverse=True)) + r")\b\.?(?:\s+(?P<an>20\d{2})\b)?"
)


def lire_date(ligne: str, date_envoi: dt.date) -> tuple[Champ[dt.date], str] | None:
    """
    Cherche une date au début d'une ligne.

    @param ligne - ligne lue, chiffres déjà corrigés
    @param date_envoi - sert à trouver l'année quand elle n'est pas écrite
    @returns la date et le reste de la ligne, ou None si la ligne ne commence pas par une date
    """
    # Même longueur que l'original seulement caractère par caractère : sinon la coupe se décale
    simple = "".join(sans_accent(c)[:1] or " " for c in ligne)
    if trouve := _CHIFFRES.match(simple):
        mois, an = int(trouve["mois"] or trouve["mois2"]), trouve["an"] or trouve["an2"]
    elif trouve := _LETTRES.match(simple):
        mois, an = MOIS[trouve["mois"]], trouve["an"]
    else:
        return None
    return _construire(int(trouve["jour"]), mois, an, date_envoi), ligne[trouve.end() :]


def _construire(jour: int, mois: int, an: str | None, date_envoi: dt.date) -> Champ[dt.date]:
    """@returns la date, ou ILLISIBLE si elle n'existe pas, comme le 31 février"""
    try:
        if an:
            return dt.date(int(an) + (2000 if len(an) == 2 else 0), mois, jour)
        date = dt.date(date_envoi.year, mois, jour)
        # « 30/12 » envoyé en janvier : c'est l'année d'avant
        return date if date <= date_envoi else dt.date(date_envoi.year - 1, mois, jour)
    except ValueError:
        return Manque.ILLISIBLE
