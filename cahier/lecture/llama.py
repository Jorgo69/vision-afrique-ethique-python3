"""
Fait lire une image par un petit modèle libre, avec llama.cpp, sur cette machine.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 16:56
@ Description: Serveur lancé pour une lecture puis arrêté : aucune photo ne sort, aucune mémoire prise entre deux pages
"""
import base64
import io
import json
import re
import socket
import subprocess
import time
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from PIL import Image

# Laisse du processeur au reste de l'API
FILS = 2
# Une page pleine fait environ 700 morceaux de texte. Au-delà, le modèle tourne en boucle
MORCEAUX_MAX = 1_500
DEMARRAGE_MAX = 120
LECTURE_MAX = 900


# Serveurs en route, à arrêter si l'API s'arrête au milieu d'une page
_EN_ROUTE: set[subprocess.Popen[bytes]] = set()


class LectureImpossible(RuntimeError):
    """Le modèle n'a pas démarré, a été trop long, ou tourne en boucle."""


@contextmanager
def serveur(programme: Path, modele: Path, vision: Path) -> Iterator[int]:
    """
    Lance llama.cpp, accessible de cette machine seulement, et l'arrête à la fin.

    @returns le port où il répond
    @throws LectureImpossible s'il ne démarre pas
    """
    with socket.socket() as libre:
        libre.bind(("127.0.0.1", 0))
        port: int = libre.getsockname()[1]
    commande = [
        str(programme), "-m", str(modele), "--mmproj", str(vision), "--host", "127.0.0.1", "--port", str(port),
        "-t", str(FILS), "-c", "8192", "-np", "1", "--jinja", "--reasoning-budget", "0", "--offline",
    ]  # fmt: skip
    # Sans journal : il pourrait répéter le texte lu
    processus = subprocess.Popen(commande, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # noqa: S603 (commande fixe)
    _EN_ROUTE.add(processus)
    try:
        _attendre(processus, port)
        yield port
    finally:
        _EN_ROUTE.discard(processus)
        processus.terminate()
        try:
            processus.wait(10)
        except subprocess.TimeoutExpired:
            processus.kill()
            processus.wait()


def tout_arreter() -> None:
    """Coupe les lectures en route : sans cela, l'arrêt de l'API attendrait plusieurs minutes."""
    for processus in list(_EN_ROUTE):
        processus.terminate()


def _attendre(processus: subprocess.Popen[bytes], port: int) -> None:
    """@throws LectureImpossible si le serveur s'arrête ou tarde trop"""
    limite = time.monotonic() + DEMARRAGE_MAX
    while time.monotonic() < limite and processus.poll() is None:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2).close()
            return
        except OSError:
            time.sleep(0.5)
    raise LectureImpossible("llama.cpp n'a pas démarré")


def demander(port: int, image: Image.Image, cote: int, consigne: str = "", systeme: str = "") -> str:
    """
    Lit une page entière, sans hasard : deux essais donnent le même texte.

    @param cote - plus grand côté envoyé. Moitié moins de points, et la lecture est deux fois plus rapide
    @param consigne - celle avec laquelle le modèle a été entraîné
    @returns le texte, une ligne par ligne de la page
    @throws LectureImpossible si la réponse est trop longue à venir, ou sans fin
    """
    image = image.copy()
    image.thumbnail((cote, cote))
    tampon = io.BytesIO()
    image.save(tampon, "JPEG", quality=95)
    adresse = "data:image/jpeg;base64," + base64.b64encode(tampon.getvalue()).decode()
    contenu: list[dict[str, object]] = [{"type": "image_url", "image_url": {"url": adresse}}]
    if consigne:
        contenu.append({"type": "text", "text": consigne})
    messages: list[dict[str, object]] = [{"role": "user", "content": contenu}]
    if systeme:
        messages.insert(0, {"role": "system", "content": systeme})
    corps = json.dumps({"messages": messages, "temperature": 0, "max_tokens": MORCEAUX_MAX}).encode()
    demande = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", corps, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(demande, timeout=LECTURE_MAX) as reponse:  # noqa: S310 (adresse locale fixe)
            choix = json.load(reponse)["choices"][0]
    except (OSError, ValueError, LookupError) as e:
        # Le texte de l'erreur pourrait contenir une partie de la page
        raise LectureImpossible(type(e).__name__) from None
    # Coupée à la limite : le modèle répétait la même chose, et de fausses ventes entreraient dans la page
    if choix.get("finish_reason") == "length":
        raise LectureImpossible("réponse sans fin")
    return nettoyer(choix["message"]["content"] or "")


def nettoyer(texte: str) -> str:
    """
    @param texte - réponse du modèle, parfois en HTML ou en Markdown
    @returns le texte seul, une ligne par ligne de tableau
    """
    texte = re.sub(r"</t[dh]>", " ", re.sub(r"</(tr|block|p|div)>|<br\s*/?>", "\n", texte))
    # Une description d'image n'est pas un texte écrit sur la page
    texte = re.sub(r"<desc>.*?</desc>", "", texte, flags=re.DOTALL)
    return re.sub(r"<[a-z/][^>]*>|^#+ |\*\*|^```\w*$", "", texte, flags=re.MULTILINE | re.IGNORECASE).strip()
