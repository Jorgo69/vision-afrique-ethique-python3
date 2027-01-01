"""
Lecture par llama.cpp : réponses nettoyées, pannes, boucles, arrêt.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 16:57
@ Description: Un faux programme répond à la place du modèle
"""
import sys
import threading
import time
from pathlib import Path

import pytest
from PIL import Image

from cahier.lecture import llama
from cahier.lecture.llama import LectureImpossible, demander, nettoyer, serveur, tout_arreter


@pytest.mark.parametrize(
    ("recu", "attendu"),
    [
        ('<block label="text" box="1 2 3 4">Awa 3 savon</block>\n<block label="text" box="1 2 3 4">Koffi</block>', "Awa 3 savon\n\nKoffi"),
        ("<table><tr><td>Awa</td><td>1 500</td></tr><tr><td>Koffi</td><td>200</td></tr></table>", "Awa 1 500 \nKoffi 200"),
        ("<desc>Une photo de 3 sacs</desc>Riz", "Riz"),
        ("# Ventes\n**Total** 5 000", "Ventes\nTotal 5 000"),
        ("3 < 5 et 7 > 2", "3 < 5 et 7 > 2"),
    ],
)
def test_nettoyer(recu: str, attendu: str) -> None:
    """Les balises partent, les sommes restent."""
    assert nettoyer(recu) == attendu


# Se comporte comme llama-server : même adresse de santé, même forme de réponse
FAUX = """#!{python}
import http.server, json, sys, time
MODE = "{mode}"
if MODE == "panne": sys.exit(1)
class Reponse(http.server.BaseHTTPRequestHandler):
    def do_GET(self): self.repondre({{}})
    def do_POST(self):
        recu = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert recu["temperature"] == 0 and recu["messages"][0]["content"][0]["image_url"]["url"].startswith("data:image/jpeg")
        if MODE == "lent": time.sleep(30)
        fin = "length" if MODE == "boucle" else "stop"
        self.repondre({{"choices": [{{"finish_reason": fin, "message": {{"content": "Awa 3 savon<br>Total 5 000"}}}}]}})
    def repondre(self, corps):
        self.send_response(200); self.end_headers(); self.wfile.write(json.dumps(corps).encode())
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", int(sys.argv[sys.argv.index("--port") + 1])), Reponse).serve_forever()
"""


def lire(tmp_path: Path, mode: str) -> str:
    """Lance le faux programme, et lui fait lire une image."""
    programme = tmp_path / "llama-server"
    programme.write_text(FAUX.format(python=sys.executable, mode=mode))
    programme.chmod(0o755)
    with serveur(programme, tmp_path / "m", tmp_path / "v") as port:
        return demander(port, Image.new("RGB", (50, 50)), 896)


def test_lecture_puis_arret(tmp_path: Path) -> None:
    """Le texte est rendu, et le programme ne reste pas en mémoire."""
    debut = time.monotonic()
    assert lire(tmp_path, "juste") == "Awa 3 savon\nTotal 5 000"
    # Arrêté aussitôt, sans attendre les 10 secondes avant l'arrêt forcé
    assert time.monotonic() - debut < 8
    assert not llama._EN_ROUTE


@pytest.mark.parametrize("mode", ["panne", "boucle"])
def test_pannes(tmp_path: Path, mode: str) -> None:
    """Programme arrêté, ou réponse sans fin : jamais de fausses lignes."""
    with pytest.raises(LectureImpossible):
        lire(tmp_path, mode)
    assert not llama._EN_ROUTE


def test_arret_pendant_une_lecture(tmp_path: Path) -> None:
    """L'API peut s'arrêter sans attendre la fin d'une page."""

    def couper() -> None:
        """Attend le départ de la lecture, puis coupe."""
        time.sleep(1.5)
        tout_arreter()

    debut = time.monotonic()
    threading.Thread(target=couper).start()
    with pytest.raises(LectureImpossible):
        lire(tmp_path, "lent")
    assert time.monotonic() - debut < 10
