"""
Corrige les lettres que l'OCR prend pour des chiffres : « s00 » pour 500.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:49
@ Description: Règle simple et sans IA, mesurée à part par le banc

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:41
"""
import re

# Confusions vues pendant l'essai (o, s), et leurs voisines habituelles (l, i)
_LETTRES = str.maketrans("oOsSlI", "005511")
# Groupe fait seulement de chiffres et de ces lettres, avec au moins un chiffre
_MELANGE = re.compile(r"\b(?=[oOsSlI]*\d)[\doOsSlI]+\b")
# Bloc de trois « zéros » écrit en lettres juste après un nombre : « 45 oo0 », « 45 ooo »
_MILLIERS = re.compile(r"(?<=\d )[oO]{3}\b")


def corriger_chiffres(texte: str) -> str:
    """
    Remplace les lettres par des chiffres, seulement à l'intérieur d'un nombre.

    @param texte - texte lu
    @returns le texte corrigé ; les mots sans chiffre collé restent intacts
    """
    corrige = _MELANGE.sub(lambda trouve: trouve.group().translate(_LETTRES), texte)
    return _MILLIERS.sub("000", corrige)
