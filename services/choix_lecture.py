"""
Modèle de lecture choisi à l'installation : léger ou précis (D-066).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 16:55
@ Description: Fichiers de chaque choix, choix gardé à côté des modèles
"""
import platform
import sys
import tarfile
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from services import modeles
from services.modeles import LECTURE_LEGERE, Fichier, ModeleRefuse, obtenir, verifier


class Lecture(StrEnum):
    """Façon de lire une page de cahier."""

    LEGER = "leger"
    PRECIS = "precis"


@dataclass(frozen=True, slots=True)
class Besoin:
    """Ce qu'un choix demande à la machine, API comprise. Mesuré avec deux processeurs (D-064)."""

    memoire_mo: int
    disque_mo: int
    attente: str
    qualite: str


BESOINS = {
    # Un serveur vendu pour 2 ou 4 Go en montre un peu moins
    Lecture.LEGER: Besoin(1_800, 100, "5 à 8 secondes par page", "42 % de lettres fausses sur des notes à la main"),
    Lecture.PRECIS: Besoin(3_600, 1_300, "2 à 3 minutes par page", "6 % de lettres fausses sur les mêmes notes"),
}

# LightOn OCR 2, licence Apache-2.0
_LIGHTON = "https://huggingface.co/ggml-org/LightOnOCR-2-1B-GGUF/resolve/7d4daf70c2856a155b1413def00f4ae59843a9cf"
MODELE_PRECIS = Fichier(
    "precis/lighton.gguf",
    f"{_LIGHTON}/LightOnOCR-2-1B-Q8_0.gguf",
    "f4cfc0ea9765a4cac22a235191c48aefa94df223419f5ab658b6201f36206d58",
)
VISION_PRECISE = Fichier(
    "precis/lighton-mmproj.gguf",
    f"{_LIGHTON}/mmproj-LightOnOCR-2-1B-Q8_0.gguf",
    "e9b45eb85b0f0afb3cc138236eec7adb75879420130e5e2049ee9af3f24e337f",
)
# Exécute le modèle sur le processeur. Licence MIT
LLAMA = Fichier(
    "precis/llama.tar.gz",
    "https://github.com/ggml-org/llama.cpp/releases/download/b13880/llama-b13880-bin-ubuntu-x64.tar.gz",
    "968a0f3ce8e134d4495c13cbe3eedbbbd3f41e5955024181b2bdbf8d9d5cb2f6",
)


def moteur_precis() -> Path:
    """@returns le programme qui exécute le modèle précis"""
    return modeles.DOSSIER / "precis" / "llama-b13880" / "llama-server"


def _fichier_du_choix() -> Path:
    """@returns où le choix est gardé : avec les modèles, pour ne jamais annoncer un modèle absent"""
    return modeles.DOSSIER / "lecture.txt"


def lecture_choisie() -> Lecture:
    """
    @returns le choix fait à l'installation, léger par défaut
    @throws ModeleRefuse si le fichier a été modifié à la main
    """
    chemin = _fichier_du_choix()
    if not chemin.exists():
        return Lecture.LEGER
    try:
        return Lecture(chemin.read_text(encoding="utf-8").strip())
    except ValueError as e:
        raise ModeleRefuse(f"{chemin.name} est illisible : {modeles.AIDE}") from e


def precis_possible() -> bool:
    """@returns True si llama.cpp est fourni pour cette machine. Les autres systèmes ne sont pas encore essayés"""
    return sys.platform == "linux" and platform.machine() == "x86_64"


def installer(choix: Lecture) -> None:
    """
    Télécharge et vérifie ce qu'il faut, puis garde le choix. Le lire léger sert toujours : il lit les pièces d'identité.

    @throws ModeleRefuse si un fichier n'est pas celui attendu. L'ancien choix reste alors en place
    """
    for fichier in LECTURE_LEGERE:
        obtenir(fichier)
    if choix is Lecture.PRECIS:
        obtenir(MODELE_PRECIS)
        obtenir(VISION_PRECISE)
        if not moteur_precis().exists():
            archive = obtenir(LLAMA)
            with tarfile.open(archive) as contenu:
                contenu.extractall(archive.parent, filter="data")
            archive.unlink()
    _fichier_du_choix().write_text(f"{choix}\n", encoding="utf-8")


def verifier_lecture() -> Lecture:
    """
    @returns le choix, dont tous les fichiers sont présents et justes
    @throws ModeleRefuse au démarrage, plutôt qu'à la première photo d'un commerçant
    """
    choix = lecture_choisie()
    for fichier in LECTURE_LEGERE:
        verifier(fichier)
    if choix is Lecture.PRECIS:
        verifier(MODELE_PRECIS)
        verifier(VISION_PRECISE)
        if not moteur_precis().is_file():
            raise ModeleRefuse(f"llama.cpp est absent : {modeles.AIDE}")
    return choix
