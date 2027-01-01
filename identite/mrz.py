"""
Lit les lignes codées d'une pièce d'identité (norme OACI 9303).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 16:11
@ Description: Chaque champ important a un chiffre de contrôle : une mauvaise lecture se voit

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 16:48
"""
import datetime as dt
import re
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

# Valeur de chaque signe, multipliée par 7, 3 puis 1
_VALEURS = {c: i for i, c in enumerate("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ")} | {"<": 0}
_POIDS = (7, 3, 1)
# Confusions courantes d'un lecteur, corrigées seulement là où la norme impose un chiffre ou une lettre
_EN_CHIFFRE = str.maketrans("OQDILZSGB", "000112568")
_EN_LETTRE = str.maketrans("01258", "OIZSB")
_LIGNE = re.compile(r"[A-Z0-9<]+")


class Format(StrEnum):
    """Forme de la pièce."""

    CARTE = "TD1"
    GRANDE_CARTE = "TD2"
    PASSEPORT = "TD3"


# Nombre de lignes et longueur
_TAILLES = {Format.CARTE: (3, 30), Format.GRANDE_CARTE: (2, 36), Format.PASSEPORT: (2, 44)}


class MrzRefusee(ValueError):
    """Lignes absentes, mal lues ou modifiées. Ne dit pas laquelle : le texte est une donnée personnelle."""


@dataclass(frozen=True, slots=True)
class Piece:
    """Ce que disent les lignes codées. Le nom n'a pas de chiffre de contrôle : il peut être mal lu."""

    format: Format
    emetteur: str
    numero: str
    nom: str
    prenoms: str
    nationalite: str
    naissance: dt.date
    sexe: str | None
    expiration: dt.date
    # La place est pleine : la norme coupe un nom trop long, sans le dire
    nom_coupe: bool

    def expiree(self, jour: dt.date) -> bool:
        """@returns True si la pièce n'est plus valable ce jour-là"""
        return self.expiration < jour


def chiffre_de_controle(texte: str) -> str:
    """
    @param texte - signes de la norme seulement
    @returns le chiffre que la norme place après ce texte
    """
    return str(sum(_VALEURS[c] * _POIDS[i % 3] for i, c in enumerate(texte)) % 10)


def lire_mrz(lignes: Sequence[str], jour: dt.date) -> Piece:
    """
    @param lignes - deux ou trois lignes lues, de haut en bas
    @param jour - date du jour, pour savoir si « 40 » veut dire 1940 ou 2040
    @returns la pièce, dont tous les chiffres de contrôle sont justes
    @throws MrzRefusee sinon
    """
    propres = [_nettoyer(ligne) for ligne in lignes]
    for forme, (nombre, longueur) in _TAILLES.items():
        # Un lecteur perd ou ajoute souvent quelques « < »
        if len(propres) == nombre and all(abs(len(ligne) - longueur) <= longueur // 3 for ligne in propres):
            ajustees = [_ajuster(ligne, longueur) for ligne in propres]
            if all(len(ligne) == longueur for ligne in ajustees):
                try:
                    return _carte(ajustees, jour) if forme is Format.CARTE else _deux_lignes(ajustees, forme, jour)
                except MrzRefusee:
                    continue
    raise MrzRefusee


def _nettoyer(ligne: str) -> str:
    """@returns la ligne en majuscules, sans espace, les guillemets lus à la place de « << » étant rétablis"""
    return re.sub(r"\s", "", ligne.upper().replace("«", "<<").replace("‹", "<"))


def _ajuster(ligne: str, longueur: int) -> str:
    """
    Rend sa longueur à une ligne en touchant seulement à sa plus longue suite de « < ».

    @returns la ligne, de mauvaise longueur ou inchangée si c'est impossible. Les contrôles décident ensuite
    """
    if not _LIGNE.fullmatch(ligne):
        return ""
    suites = list(re.finditer(r"<+", ligne))
    manque = longueur - len(ligne)
    if not manque or not suites:
        return ligne
    suite = max(suites, key=lambda s: len(s.group()))
    return ligne[: suite.start()] + "<" * max(1, len(suite.group()) + manque) + ligne[suite.end() :]


def _controler(texte: str, chiffre: str) -> None:
    """@throws MrzRefusee si le chiffre de contrôle est faux"""
    if chiffre_de_controle(texte) != chiffre.translate(_EN_CHIFFRE):
        raise MrzRefusee


def _date(texte: str, chiffre: str, jour: dt.date, passee: bool) -> tuple[str, dt.date]:
    """
    @param passee - True pour une naissance, qui ne peut pas être dans le futur
    @returns les six chiffres corrigés, et la date
    """
    chiffres = texte.translate(_EN_CHIFFRE)
    _controler(chiffres, chiffre)
    try:
        annee, mois, numero = (int(chiffres[i : i + 2]) for i in (0, 2, 4))
        date = dt.date(2000 + annee, mois, numero)
        return chiffres, date.replace(year=date.year - 100) if passee and date > jour else date
    except ValueError as e:
        raise MrzRefusee from e


def _numero(texte: str, chiffre: str, suite: str = "") -> str:
    """
    Jamais corrigé : essayer « O » à la place de « 0 » finit par donner un contrôle juste avec un faux numéro.

    @param suite - champ libre. La norme y met la fin d'un numéro de plus de neuf signes, puis son chiffre de contrôle
    @returns le numéro seul
    @throws MrzRefusee si le contrôle est faux, ou s'il n'y a pas de numéro
    """
    fin = suite.partition("<")[0]
    if chiffre == "<" and len(fin) > 1:
        texte, chiffre = texte + fin[:-1], fin[-1]
    _controler(texte, chiffre)
    if not texte.strip("<"):
        raise MrzRefusee
    return texte.strip("<")


def _noms(texte: str) -> tuple[str, str]:
    """@returns le nom et les prénoms"""
    nom, _, prenoms = texte.translate(_EN_LETTRE).strip("<").partition("<<")
    return re.sub("<+", " ", nom).strip(), re.sub("<+", " ", prenoms).strip()


def _etat(texte: str) -> str:
    """@returns le code d'un pays, en lettres"""
    return texte.translate(_EN_LETTRE).strip("<")


def _piece(forme: Format, emetteur: str, noms: str, numero: str, suite: tuple[str, str, dt.date, dt.date]) -> Piece:
    """@returns la pièce, une fois tous les contrôles passés"""
    nom, prenoms = _noms(noms)
    nationalite, sexe, naissance, expiration = suite
    return Piece(
        forme, _etat(emetteur), numero, nom, prenoms, _etat(nationalite), naissance, sexe if sexe in "MF" else None, expiration,
        not noms.endswith("<"),
    )


def _deux_lignes(lignes: Sequence[str], forme: Format, jour: dt.date) -> Piece:
    """@returns un passeport ou une grande carte"""
    haut, bas = lignes
    # Un passeport n'a jamais plus de neuf signes : son champ libre a un autre usage
    brut, numero = bas[:9], _numero(bas[:9], bas[9], bas[28:35] if forme is Format.GRANDE_CARTE else "")
    naissance, ne_le = _date(bas[13:19], bas[19], jour, passee=True)
    expiration, fin = _date(bas[21:27], bas[27], jour, passee=False)
    # Le dernier chiffre contrôle tout : il attrape deux erreurs qui se compensent
    chiffres = [bas[i].translate(_EN_CHIFFRE) for i in (9, 19, 27)]
    _controler(brut + chiffres[0] + naissance + chiffres[1] + expiration + chiffres[2] + bas[28:-1], bas[-1])
    return _piece(forme, haut[2:5], haut[5:], numero, (bas[10:13], bas[20], ne_le, fin))


def _carte(lignes: Sequence[str], jour: dt.date) -> Piece:
    """@returns une carte au format bancaire, trois lignes"""
    haut, milieu, noms = lignes
    brut, numero = haut[5:14], _numero(haut[5:14], haut[14], haut[15:])
    naissance, ne_le = _date(milieu[:6], milieu[6], jour, passee=True)
    expiration, fin = _date(milieu[8:14], milieu[14], jour, passee=False)
    chiffres = [c.translate(_EN_CHIFFRE) for c in (haut[14], milieu[6], milieu[14])]
    tout = brut + chiffres[0] + haut[15:] + naissance + chiffres[1] + expiration + chiffres[2] + milieu[18:29]
    _controler(tout, milieu[29])
    return _piece(Format.CARTE, haut[2:5], noms, numero, (milieu[15:18], milieu[7], ne_le, fin))
