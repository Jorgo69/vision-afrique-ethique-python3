"""
Télécharge les modèles de visage et vérifie qu'ils n'ont pas été modifiés.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 23:53
@ Description: Adresses officielles et empreintes SHA-256 de YuNet, SFace et AuraFace
"""
import hashlib
import urllib.request
from dataclasses import dataclass
from pathlib import Path

DOSSIER = Path(__file__).parent / "modeles"
_ZOO = "https://github.com/opencv/opencv_zoo/raw/main/models"


class ModeleRefuse(RuntimeError):
    """Le fichier n'est pas celui attendu."""


@dataclass(frozen=True)
class Fichier:
    """Fichier de modèle et son empreinte, relevée le 26/12/2026."""

    nom: str
    url: str
    sha256: str


# Licence MIT
YUNET = Fichier(
    "yunet.onnx",
    f"{_ZOO}/face_detection_yunet/face_detection_yunet_2023mar.onnx",
    "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
)
# Licence Apache-2.0
SFACE = Fichier(
    "sface.onnx",
    f"{_ZOO}/face_recognition_sface/face_recognition_sface_2021dec.onnx",
    "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79",
)
# Licence Apache-2.0. Les autres fichiers de ce dépôt portent les noms de ceux d'InsightFace : ne pas les prendre
AURAFACE = Fichier(
    "auraface.onnx",
    "https://huggingface.co/fal/AuraFace-v1/resolve/main/glintr100.onnx",
    "a7933ea5330113b01c9b60351d8f4c33003f145d8470ac5f0e52ee2effe25c60",
)


def _telecharger(url: str) -> bytes:
    """@returns le contenu d'une adresse écrite dans ce fichier"""
    with urllib.request.urlopen(url, timeout=60) as reponse:  # noqa: S310 - adresses https fixes ci-dessus
        contenu: bytes = reponse.read()
    return contenu


def obtenir(fichier: Fichier, dossier: Path = DOSSIER) -> Path:
    """
    Donne le chemin d'un modèle vérifié, en le téléchargeant s'il manque.

    @param fichier - modèle voulu
    @param dossier - où le garder
    @returns le chemin du fichier
    @throws ModeleRefuse si le contenu ne correspond pas à l'empreinte
    """
    chemin = dossier / fichier.nom
    contenu = chemin.read_bytes() if chemin.exists() else _telecharger(fichier.url)
    # Vérifier aussi un fichier déjà présent : il a pu être coupé ou remplacé
    if hashlib.sha256(contenu).hexdigest() != fichier.sha256:
        raise ModeleRefuse(f"{fichier.nom} n'est pas le fichier attendu")
    if not chemin.exists():
        dossier.mkdir(parents=True, exist_ok=True)
        chemin.write_bytes(contenu)
    return chemin
