"""
Petits modèles libres qui lisent une page entière, avec llama.cpp, sur ce PC (D-064).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 15:11
@ Description: Un serveur local par modèle, arrêté à la fin : aucune photo ne sort du PC
"""
import base64
import io
import json
import os
import re
import subprocess
import time
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

MODELES = Path(__file__).parent / "modeles"
VLM = MODELES / "vlm"
PORT = 8031
# Comme le serveur visé : deux processeurs, 2 Go (D-064)
FILS = 2
# Plus grand côté de la photo. La moitié des points divise le temps par plus de deux
COTE = int(os.environ.get("BANC_COTE", "896"))
# Une page pleine fait environ 700 morceaux de texte. Au-delà, le modèle tourne en boucle
MORCEAUX_MAX = 1500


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


def nettoyer(texte: str) -> str:
    """
    @param texte - réponse du modèle, parfois en HTML ou en Markdown
    @returns le texte seul, une ligne par ligne de tableau
    """
    texte = re.sub(r"</t[dh]>", " ", re.sub(r"</(tr|block|p|div)>|<br\s*/?>", "\n", texte))
    # Une description d'image n'est pas un texte écrit sur la page
    texte = re.sub(r"<desc>.*?</desc>", "", texte, flags=re.DOTALL)
    return re.sub(r"<[a-z/][^>]*>|^#+ |\*\*|^```\w*$", "", texte, flags=re.MULTILINE | re.IGNORECASE).strip()


@contextmanager
def _serveur(modele: Modele) -> Iterator[None]:
    """
    Lance llama.cpp, accessible de ce PC seulement, et l'arrête à la fin.

    @throws RuntimeError s'il ne démarre pas en deux minutes
    """
    commande = [
        str(MODELES / "llama" / "llama-server"), "-m", str(VLM / f"{modele.fichier}.gguf"),
        "--mmproj", str(VLM / f"{modele.fichier}-mmproj.gguf"), "--host", "127.0.0.1", "--port", str(PORT),
        "-t", str(FILS), "-c", "8192", "-np", "1", "--jinja", "--reasoning-budget", "0", "--offline",
    ]  # fmt: skip
    journal = (MODELES / "serveur.log").open("w")
    processus = subprocess.Popen(commande, stdout=journal, stderr=journal)  # noqa: S603 (commande fixe)
    try:
        for _ in range(240):
            if processus.poll() is not None:
                break
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2)
                break
            except OSError:
                time.sleep(0.5)
        else:
            raise RuntimeError(f"llama.cpp n'a pas démarré, voir {journal.name}")
        if processus.poll() is not None:
            raise RuntimeError(f"llama.cpp s'est arrêté, voir {journal.name}")
        # Hors du « try » : une page trop lente ne doit pas passer pour un serveur absent
        yield
    finally:
        processus.terminate()
        processus.wait()
        journal.close()


@contextmanager
def lecteur(nom: str) -> Iterator[Callable[[Image.Image], str]]:
    """
    @param nom - clé de MODELES_VLM
    @returns la fonction de lecture, valable tant que le serveur tourne
    """
    modele = MODELES_VLM[nom]()

    def lire(image: Image.Image) -> str:
        """Lit une page entière, sans hasard : deux essais donnent le même texte."""
        image = image.copy()
        image.thumbnail((COTE, COTE))
        tampon = io.BytesIO()
        image.save(tampon, "JPEG", quality=95)
        adresse = "data:image/jpeg;base64," + base64.b64encode(tampon.getvalue()).decode()
        contenu: list[dict[str, object]] = [{"type": "image_url", "image_url": {"url": adresse}}]
        if modele.consigne:
            contenu.append({"type": "text", "text": modele.consigne})
        messages: list[dict[str, object]] = [{"role": "user", "content": contenu}]
        if modele.systeme:
            messages.insert(0, {"role": "system", "content": modele.systeme})
        corps = {"messages": messages, "temperature": 0, "max_tokens": MORCEAUX_MAX}
        demande = urllib.request.Request(
            f"http://127.0.0.1:{PORT}/v1/chat/completions", json.dumps(corps).encode(), {"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(demande, timeout=900) as reponse:  # noqa: S310 (adresse locale fixe)
            return nettoyer(json.load(reponse)["choices"][0]["message"]["content"] or "")

    with _serveur(modele):
        yield lire
