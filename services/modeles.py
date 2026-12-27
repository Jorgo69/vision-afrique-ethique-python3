"""
Fichiers des modèles de visage et de lecture, vérifiés par leur empreinte SHA-256 (D-046).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 08:58
@ Description: Téléchargement volontaire, vérification à chaque démarrage

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:52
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

# Lecture d'un cahier : PP-OCRv6 petit, et le sens du texte. Licence Apache-2.0 (D-059)
_OCR = "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx"
OCR_POSITION = Fichier(
    "PP-OCRv6_det_small.onnx",
    f"{_OCR}/PP-OCRv6/det/PP-OCRv6_det_small.onnx",
    "090f04abcd9d9a7498bc4ebf677e4cb9bdce1fe4197ddb7e529f1ef44e1ff94f",
)
OCR_LECTURE = Fichier(
    "PP-OCRv6_rec_small.onnx",
    f"{_OCR}/PP-OCRv6/rec/PP-OCRv6_rec_small.onnx",
    "6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884",
)
OCR_SENS = Fichier(
    "ch_ppocr_mobile_v2.0_cls_mobile.onnx",
    f"{_OCR}/PP-OCRv4/cls/ch_ppocr_mobile_v2.0_cls_mobile.onnx",
    "e47acedf663230f8863ff1ab0e64dd2d82b838fceb5957146dab185a89d6215c",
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
    for voulu in (YUNET, SFACE, OCR_POSITION, OCR_LECTURE, OCR_SENS):
        print(f"{obtenir(voulu)} : vérifié")
