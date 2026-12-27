"""
Découpe une ligne lue en mots, nombres et mots clés.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:41
@ Description: Aucun chiffre ne disparaît : ce qui n'est pas compris est dit illisible
"""
import re
import unicodedata
from dataclasses import dataclass
from enum import Enum

from cahier.lecture.chiffres import corriger_chiffres


class Cle(Enum):
    """Mot qui dit à quoi sert le nombre suivant."""

    PRIX = "prix"
    TOTAL = "total"
    PAYE = "paye"
    RESTE = "reste"


@dataclass(frozen=True, slots=True)
class Mot:
    """Mot sans chiffre."""

    texte: str


@dataclass(frozen=True, slots=True)
class Nombre:
    """Nombre lu, en millièmes pour garder les quantités décimales exactes."""

    milliemes: int


@dataclass(frozen=True, slots=True)
class Illisible:
    """Morceau qui contient un chiffre, ou en remplace un, sans donner un nombre sûr."""


type Jeton = Mot | Nombre | Cle | Illisible

# Sans accent, et « pay » car le moteur perd souvent le « é » final
_CLES = {
    Cle.RESTE: "reste rest restant doit dette credit",
    Cle.PAYE: "pay paye payee payer paie avance acompte verse versee donne regle reglee rembourse",
    Cle.TOTAL: "total soit somme =",
    Cle.PRIX: "pu prix x × * @",
}
CLES = {mot: cle for cle, mots in _CLES.items() for mot in mots.split()}

# Un litre collé au nombre : sans cela, « 1l huile » deviendrait 11
_LITRE = re.compile(r"\b(\d+)\s?[lL]\b(?=\s+(?:de\s|d['’]|[^\W\d_]{3}))")
_MONNAIE = re.compile(r"(?<=\d)\s*(?:f\.?\s?cfa|cfa|xof|francs?|frs?|f)\b\.?", re.IGNORECASE)
# « 2x15000 », « 2 à 15 000 » et « riz à 500 » : signe du prix. « a » seul est aussi le verbe de « Awa a payé »
_FOIS = re.compile(r"(?<=\d)\s*[xX×*]\s*(?=\d)|(?<=\s)[àÀ@]\s*(?=\d)|(?<=\d)\s+a\s+(?=\d)")
_JETON = re.compile(
    r"(?P<nombre>\d{1,3}(?:[ .,\u00a0\u202f]\d{3})+(?![\w%])(?![.,]\d)|\d+(?:[.,]\d{1,3})?(?![\w%])(?![.,]\d))"
    r"|(?P<mot>[^\W\d_]+(?:['’.-][^\W\d_]+)*\.?(?!\w)|[=×*@])"
    r"|(?P<autre>[^\s]*\d[^\s]*|\S)"
)
_MILLIERS = re.compile(r"\d{1,3}(?:[ .,\u00a0\u202f]\d{3})+")
# Restes d'un nombre coupé : « 200 s » était sans doute 2 005 ou 200 500
_LETTRES_CHIFFRES = re.compile(r"[oOsSlI]{1,3}")


def sans_accent(texte: str) -> str:
    """@returns le texte en minuscules et sans accent, pour comparer des mots"""
    decompose = unicodedata.normalize("NFKD", texte.casefold())
    return "".join(c for c in decompose if not unicodedata.combining(c))


def lettres_corrigees(texte: str) -> bool:
    """@returns True si des lettres ont été prises pour des chiffres : la lecture est moins sûre (D-030)"""
    sans_litre = _LITRE.sub(r"\1 litre", texte)
    return corriger_chiffres(sans_litre) != sans_litre


def preparer(texte: str) -> str:
    """
    Corrige les chiffres et enlève la monnaie.

    @param texte - ligne lue
    @returns la ligne sur laquelle les nombres se cherchent
    """
    lisible = "".join(c if c.isprintable() else " " for c in texte)
    corrige = corriger_chiffres(_LITRE.sub(r"\1 litre", lisible))
    return _FOIS.sub(" x ", _MONNAIE.sub(" ", corrige))


def _nombre(texte: str) -> Nombre | Illisible:
    """@returns la valeur d'un nombre, ou Illisible s'il commence par un zéro de trop"""
    if _MILLIERS.fullmatch(texte):
        chiffres, decimales = re.sub(r"\D", "", texte), ""
    else:
        chiffres, _, decimales = texte.replace(",", ".").partition(".")
    # « 022 » ou « 00 » : il manque sans doute le début
    if len(chiffres) > 1 and chiffres.startswith("0"):
        return Illisible()
    # Au-delà, ce n'est plus une somme, et convertir coûterait cher
    if len(chiffres) > 15 or not chiffres.isascii():
        return Illisible()
    return Nombre(int(chiffres) * 1000 + int(decimales.ljust(3, "0")))


def decouper(ligne: str) -> list[Jeton]:
    """
    @param ligne - ligne déjà passée par `preparer`
    @returns ses morceaux, dans l'ordre ; la ponctuation seule est ignorée
    """
    jetons: list[Jeton] = []
    for trouve in _JETON.finditer(ligne):
        texte = trouve.group()
        if trouve["nombre"]:
            # « 20z 500 » : le début est abîmé, donc la fin seule serait une fausse somme
            if jetons and isinstance(jetons[-1], Illisible):
                continue
            nombre = _nombre(texte)
            # « 5 00 » : un seul nombre, dont un chiffre s'est perdu
            if isinstance(nombre, Illisible) and jetons and isinstance(jetons[-1], Nombre):
                jetons.pop()
            jetons.append(nombre)
        elif trouve["mot"]:
            cle = CLES.get(sans_accent(texte).rstrip("."))
            if cle:
                jetons.append(cle)
            elif jetons and isinstance(jetons[-1], Nombre) and _LETTRES_CHIFFRES.fullmatch(texte):
                jetons[-1] = Illisible()
            else:
                jetons.append(Mot(texte))
        elif any(c.isdigit() for c in texte):
            jetons.append(Illisible())
    return jetons
