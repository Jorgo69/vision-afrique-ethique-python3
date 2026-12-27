"""
Garde et relit les essais de preuve de vie, dans donnees-privees/ seulement.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:05
@ Description: Un dossier par personne, sans nom, effaçable d'un coup
"""
import json
import re
import secrets
import shutil
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from services.pose import Sens

DOSSIER = Path("donnees-privees/vivant")
# « vraie » : la personne elle-même. Les autres sont des attaques avec son image
TYPES = ("vraie", "papier", "ecran", "video")
# Un code, jamais un nom : les dossiers ne disent pas qui est photographié
_CODE = re.compile(r"p[0-9]{2}")


@dataclass(frozen=True)
class Essai:
    """Un défi joué devant la caméra, réussi ou non."""

    personne: str
    type: str
    ordres: tuple[Sens, ...]
    photos: tuple[bytes, ...]


def _dossier_de(personne: str, racine: Path) -> Path:
    """
    @returns le dossier d'une personne
    @throws ValueError si le code n'a pas la forme p01 : il sert de nom de dossier
    """
    if not _CODE.fullmatch(personne):
        raise ValueError("Code attendu : p suivi de deux chiffres, par exemple p01")
    return racine / personne


def garder(essai: Essai, racine: Path = DOSSIER) -> Path:
    """
    Enregistre un essai. À n'appeler qu'avec l'accord de la personne.

    @param essai - photos et mouvements demandés
    @param racine - dossier des captures
    @returns le dossier créé
    @throws ValueError si l'essai est mal formé
    """
    if essai.type not in TYPES or len(essai.photos) != len(essai.ordres):
        raise ValueError("Essai mal formé")
    base = _dossier_de(essai.personne, racine)
    # Une fin au hasard : deux essais dans la même seconde ne s'écrasent pas
    dossier = base / essai.type / f"{datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(3)}"
    dossier.mkdir(parents=True)
    for numero, photo in enumerate(essai.photos, start=1):
        (dossier / f"{numero}.jpg").write_bytes(photo)
    # En dernier : un essai interrompu n'a pas ce fichier, et ne sera pas relu
    (dossier / "ordres.json").write_text(json.dumps([ordre.value for ordre in essai.ordres]))
    return dossier


def relire(racine: Path = DOSSIER) -> Iterator[Essai]:
    """@returns tous les essais complets, du plus ancien au plus récent pour chaque personne et chaque type"""
    for fichier in sorted(racine.glob("p[0-9][0-9]/*/*/ordres.json")):
        ordres = tuple(Sens(valeur) for valeur in json.loads(fichier.read_text()))
        photos = tuple((fichier.parent / f"{n}.jpg").read_bytes() for n in range(1, len(ordres) + 1))
        yield Essai(fichier.parts[-4], fichier.parts[-3], ordres, photos)


def effacer(personne: str, racine: Path = DOSSIER) -> int:
    """
    Efface toutes les captures d'une personne, à sa demande.

    @returns le nombre d'essais effacés
    @throws ValueError si le code est mal formé
    """
    dossier = _dossier_de(personne, racine)
    if not dossier.is_dir():
        return 0
    nombre = len(list(dossier.glob("*/*/")))
    shutil.rmtree(dossier)
    return nombre


def compter(essais: Sequence[Essai]) -> dict[str, int]:
    """@returns le nombre d'essais de chaque type, pour savoir ce qu'il reste à faire"""
    return {type_: sum(essai.type == type_ for essai in essais) for type_ in TYPES}
