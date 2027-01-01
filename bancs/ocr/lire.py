"""
Lit un dossier de pages avec un seul moteur OCR.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:34
@ Description: Lancé par comparer.py dans un processus séparé, pour mesurer la mémoire de chaque moteur

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:52

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 15:11
"""
import json
import resource
import sys
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from bancs.ocr.vlm import MODELES_VLM, lecteur
from cahier.lecture.lignes import Morceau, assembler

MODELES = Path(__file__).parent / "modeles"
# Deux fils : proche d'un petit serveur, et ménage le PC
FILS = 2
type Lecteur = Callable[[Image.Image], str]


def _rapidocr(version: str, taille: str, langue: str) -> Lecteur:
    """
    Prépare un modèle PP-OCR.

    @param version - "PP-OCRv5" ou "PP-OCRv6"
    @param taille - taille du modèle
    @param langue - "latin" pour la v5 ; la v6 a un seul modèle pour toutes ses langues
    @returns la fonction de lecture
    """
    from rapidocr import LangDet, LangRec, ModelType, OCRVersion, RapidOCR

    moteur = RapidOCR(
        params={
            "Global.model_root_dir": str(MODELES),
            "Global.log_level": "error",
            "EngineConfig.onnxruntime.intra_op_num_threads": FILS,
            "Det.ocr_version": OCRVersion(version),
            "Det.model_type": ModelType(taille),
            "Det.lang_type": LangDet.CH,
            "Rec.ocr_version": OCRVersion(version),
            "Rec.model_type": ModelType(taille),
            "Rec.lang_type": LangRec(langue),
        }
    )

    def lire(image: Image.Image) -> str:
        """Lit une image et remet les morceaux en lignes."""
        # PP-OCR attend les couleurs dans l'ordre bleu, vert, rouge
        resultat = moteur(np.asarray(image)[:, :, ::-1])
        if resultat.boxes is None or resultat.txts is None:
            return ""
        mots = []
        for coins, texte in zip(resultat.boxes, resultat.txts, strict=True):
            haut, bas = coins[:2, 1].mean(), coins[2:, 1].mean()
            mots.append(Morceau(texte, float(coins[:, 0].min()), float((haut + bas) / 2), float(bas - haut)))
        return assembler(mots)

    return lire


def _tesseract() -> Lecteur:
    """@returns la fonction de lecture de Tesseract, modèle français le plus précis"""
    import tesserocr

    api = tesserocr.PyTessBaseAPI(path=str(MODELES), lang="fra", psm=tesserocr.PSM.SINGLE_BLOCK)

    def lire(image: Image.Image) -> str:
        """Lit une image."""
        api.SetImage(image)
        return str(api.GetUTF8Text())

    return lire


MOTEURS: dict[str, Callable[[], Lecteur]] = {
    "ppocr-v5-latin": lambda: _rapidocr("PP-OCRv5", "mobile", "latin"),
    "ppocr-v6-petit": lambda: _rapidocr("PP-OCRv6", "small", "ch"),
    "ppocr-v6-moyen": lambda: _rapidocr("PP-OCRv6", "medium", "ch"),
    "tesseract-fra": _tesseract,
}


def main(nom: str, images: list[Path], sortie: Path) -> None:
    """
    Lit chaque page et écrit textes, durées et mémoire dans un fichier.

    @param nom - moteur à utiliser
    @param images - pages à lire
    @param sortie - fichier JSON à écrire, car il contient des données privées
    """
    if nom in MODELES_VLM:
        with lecteur(nom) as lire:
            pages = _lire_pages(lire, images)
        # llama.cpp est un autre processus, compté une fois arrêté
        qui = resource.RUSAGE_CHILDREN
    else:
        pages, qui = _lire_pages(MOTEURS[nom](), images), resource.RUSAGE_SELF
    # Sous Linux, ru_maxrss est en Kio
    memoire = resource.getrusage(qui).ru_maxrss // 1024
    sortie.write_text(json.dumps({"pages": pages, "memoire_mo": memoire}, ensure_ascii=False, indent=1), encoding="utf-8")


def _lire_pages(lire: Lecteur, images: list[Path]) -> dict[str, dict[str, str | float]]:
    """@returns le texte et la durée de chaque page"""
    pages: dict[str, dict[str, str | float]] = {}
    for chemin in images:
        # Un téléphone enregistre souvent la photo couchée, avec une note disant de la tourner
        image = ImageOps.exif_transpose(Image.open(chemin)).convert("RGB")
        debut = time.perf_counter()
        texte = lire(image)
        pages[chemin.name] = {"texte": texte, "secondes": time.perf_counter() - debut}
    return pages


if __name__ == "__main__":
    main(sys.argv[1], [Path(p) for p in sys.argv[3:]], Path(sys.argv[2]))
