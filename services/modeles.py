"""
Fichiers des modèles de visage et de lecture, vérifiés par leur empreinte SHA-256 (D-046).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 08:58
@ Description: Téléchargement volontaire, vérification à chaque démarrage

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:52

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 16:55
"""
import hashlib
import shutil
import urllib.request
from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path
from typing import IO

DOSSIER = Path(__file__).parent.parent / "modeles"
_ZOO = "https://github.com/opencv/opencv_zoo/raw/main/models"
AIDE = "lancez : python -m services.installer"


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


VISAGE = (YUNET, SFACE)
LECTURE_LEGERE = (OCR_POSITION, OCR_LECTURE, OCR_SENS)


def _ouvrir(url: str) -> AbstractContextManager[IO[bytes]]:
    """@returns de quoi lire une adresse écrite dans le code, jamais fournie par un appelant"""
    reponse: AbstractContextManager[IO[bytes]] = urllib.request.urlopen(url, timeout=60)  # noqa: S310 - adresses https fixes
    return reponse


def _controler(fichier: Fichier, chemin: Path) -> None:
    """@throws ModeleRefuse si le contenu a été coupé, modifié ou remplacé"""
    # Lu par morceaux : un modèle peut dépasser 1 Go
    with chemin.open("rb") as contenu:
        empreinte = hashlib.file_digest(contenu, "sha256").hexdigest()
    if empreinte != fichier.sha256:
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
    _controler(fichier, chemin)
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
        chemin.parent.mkdir(parents=True, exist_ok=True)
        # Nom provisoire : un téléchargement coupé ou modifié ne passe jamais pour un bon fichier
        provisoire = chemin.with_name(f"{chemin.name}.part")
        try:
            with _ouvrir(fichier.url) as recu, provisoire.open("wb") as sortie:
                shutil.copyfileobj(recu, sortie, 1024 * 1024)
            _controler(fichier, provisoire)
            provisoire.rename(chemin)
        finally:
            provisoire.unlink(missing_ok=True)
        return chemin
    return verifier(fichier, dossier)


if __name__ == "__main__":
    for voulu in (*VISAGE, *LECTURE_LEGERE):
        print(f"{obtenir(voulu)} : vérifié")
