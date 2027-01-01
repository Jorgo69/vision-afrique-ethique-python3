"""
Petits modèles libres qui lisent une page entière, avec llama.cpp, sur ce PC (D-064).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 15:11
@ Description: Un serveur local par modèle, arrêté à la fin : aucune photo ne sort du PC
"""
import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from cahier.lecture.llama import demander, serveur

MODELES = Path(__file__).parent / "modeles"
VLM = MODELES / "vlm"
# Plus grand côté de la photo. La moitié des points divise le temps par plus de deux
COTE = int(os.environ.get("BANC_COTE", "896"))


@dataclass(frozen=True, slots=True)
class Modele:
    """Ce qui change d'un modèle à l'autre."""

    fichier: str
    # Chaque modèle a été entraîné avec sa propre consigne
    consigne: str
    systeme: str = ""


def _soma() -> Modele:
    """@returns Soma avec les consignes fournies par ses auteurs"""
    systeme, consigne = ((VLM / f"soma_{nom}.txt").read_text(encoding="utf-8").strip() for nom in ("system", "user"))
    return Modele("soma", consigne, systeme)


MODELES_VLM: dict[str, Callable[[], Modele]] = {
    "soma-1x-lite": _soma,
    "glm-ocr": lambda: Modele("glm", "Text Recognition:"),
    "paddleocr-vl-1.8": lambda: Modele("paddle", "OCR:"),
    "lighton-ocr-2": lambda: Modele("lighton", ""),
    "ovis-ocr-2": lambda: Modele("ovis", (
        "Extract all readable content from the image in natural human reading order and output the result as a single "
        "Markdown document. Format tables as HTML: <table>...</table>. Transcribe all other text as standard Markdown. "
        "Preserve the original text without translation or paraphrasing."
    )),
}


@contextmanager
def lecteur(nom: str) -> Iterator[Callable[[Image.Image], str]]:
    """
    @param nom - clé de MODELES_VLM
    @returns la fonction de lecture, valable tant que le serveur tourne
    """
    modele = MODELES_VLM[nom]()
    with serveur(MODELES / "llama" / "llama-server", VLM / f"{modele.fichier}.gguf", VLM / f"{modele.fichier}-mmproj.gguf") as port:
        yield lambda image: demander(port, image, COTE, modele.consigne, modele.systeme)
