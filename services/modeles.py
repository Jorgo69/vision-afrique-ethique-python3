"""
Fichiers des modèles de visage, vérifiés par leur empreinte SHA-256 (D-046).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 08:58
@ Description: Téléchargement volontaire, vérification à chaque démarrage
"""
import hashlib
import urllib.request
from dataclasses import dataclass
from pathlib import Path

DOSSIER = Path(__file__).parent.parent / "modeles"
_ZOO = "https://github.com/opencv/opencv_zoo/raw/main/models"
AIDE = "lancez : python -m services.modeles"


class ModeleRefuse(RuntimeError):
    """Le fichier du modèle est absent, ou n'est pas celui attendu."""


@dataclass(frozen=True)
class Fichier:
    """Fichier de modèle et son empreinte, relevée le 26/12/2026."""

    nom: str
    url: str
    sha256: str


# Trouve les visages. Licence MIT
YUNET = Fichier(
    "yunet.onnx",
    f"{_ZOO}/face_detection_yunet/face_detection_yunet_2023mar.onnx",
    "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
)
# Calcule l'empreinte d'un visage. Licence Apache-2.0
SFACE = Fichier(
    "sface.onnx",
    f"{_ZOO}/face_recognition_sface/face_recognition_sface_2021dec.onnx",
    "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79",
)


def _telecharger(url: str) -> bytes:
    """@returns le contenu d'une adresse écrite dans le code, jamais fournie par un appelant"""
    with urllib.request.urlopen(url, timeout=60) as reponse:  # noqa: S310 - adresses https fixes
        contenu: bytes = reponse.read()
    return contenu


def _controler(fichier: Fichier, contenu: bytes) -> None:
    """@throws ModeleRefuse si le contenu a été coupé, modifié ou remplacé"""
    if hashlib.sha256(contenu).hexdigest() != fichier.sha256:
        raise ModeleRefuse(f"{fichier.nom} n'est pas le fichier attendu : supprimez-le puis {AIDE}")


def verifier(fichier: Fichier, dossier: Path | None = None) -> Path:
    """
    Vérifie un modèle déjà présent. Ne télécharge jamais rien.

    @param fichier - modèle voulu
    @param dossier - où il est gardé, DOSSIER par défaut
    @returns son chemin
    @throws ModeleRefuse s'il est absent ou modifié
    """
    chemin = (dossier or DOSSIER) / fichier.nom
    if not chemin.is_file():
        raise ModeleRefuse(f"{fichier.nom} est absent : {AIDE}")
    _controler(fichier, chemin.read_bytes())
    return chemin


def obtenir(fichier: Fichier, dossier: Path | None = None) -> Path:
    """
    Télécharge un modèle s'il manque, puis le vérifie. Pour l'installation et les bancs, pas pour l'API.

    @param fichier - modèle voulu
    @param dossier - où le garder, DOSSIER par défaut
    @returns son chemin
    @throws ModeleRefuse si le contenu n'est pas celui attendu
    """
    chemin = (dossier or DOSSIER) / fichier.nom
    if not chemin.exists():
        contenu = _telecharger(fichier.url)
        # Vérifier avant d'écrire : un mauvais fichier ne doit jamais rester sur le disque
        _controler(fichier, contenu)
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_bytes(contenu)
    return verifier(fichier, dossier)


if __name__ == "__main__":
    for voulu in (YUNET, SFACE):
        print(f"{obtenir(voulu)} : vérifié")
