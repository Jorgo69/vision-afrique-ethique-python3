"""
Lit le texte d'une image avec PP-OCRv6, sur le serveur, sans service extérieur (D-059).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:52
@ Description: Position et texte de chaque morceau, page remise droite

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 16:13
"""
import threading
from collections.abc import Sequence
from typing import Protocol

import numpy as np
from cv2.typing import MatLike
from numpy.typing import NDArray
from rapidocr import RapidOCR
from rapidocr.ch_ppocr_cls import TextClsOutput
from rapidocr.utils.output import RapidOCROutput

from cahier.lecture.lignes import Morceau
from services.modeles import OCR_LECTURE, OCR_POSITION, OCR_SENS, verifier

# Laisse des cœurs au reste de l'API pendant une lecture
FILS = 2


class Moteur(Protocol):
    """Ce que la lecture attend d'un moteur. Un autre peut le remplacer après T-02."""

    def lire(self, image: MatLike, sens: bool = True) -> list[Morceau]:
        """@returns les morceaux de texte trouvés, dans un ordre quelconque"""
        ...


class _AvecSens(RapidOCR):
    """Retient si le texte était à l'envers : RapidOCR le corrige sans le dire."""

    envers = False

    def cls_and_rotate(self, img: list[MatLike]) -> tuple[list[MatLike], TextClsOutput]:
        """Compte les morceaux retournés."""
        images, sens = super().cls_and_rotate(img)
        retournes = self.get_rotated_180_flags(sens) or []
        # Un morceau court se trompe parfois : la page entière décide
        self.envers = 2 * sum(retournes) > len(retournes)
        return images, sens


class PPOCR:
    """PP-OCRv6 petit, exécuté par onnxruntime."""

    def __init__(self) -> None:
        """
        Vérifie puis prépare les modèles.

        @throws ModeleRefuse si un fichier est absent ou modifié
        """
        self._ocr = _AvecSens(
            params={
                "Global.log_level": "error",
                "EngineConfig.onnxruntime.intra_op_num_threads": FILS,
                # Chemins donnés : RapidOCR ne télécharge alors rien
                "Det.model_path": str(verifier(OCR_POSITION)),
                "Rec.model_path": str(verifier(OCR_LECTURE)),
                "Cls.model_path": str(verifier(OCR_SENS)),
            }
        )
        # Le sens de la dernière page est gardé dans l'objet : une seule lecture à la fois
        self._verrou = threading.Lock()

    def lire(self, image: MatLike, sens: bool = True) -> list[Morceau]:
        """
        @param image - photo en couleurs, dans l'ordre d'OpenCV
        @param sens - False pour ne retourner aucun morceau : une ligne pleine de « < » paraît à l'envers
        @returns les morceaux, placés comme si la photo avait été prise droite
        """
        with self._verrou:
            self._ocr.envers = False
            resultat = self._ocr(image, use_cls=sens)
            envers = self._ocr.envers
        # Sans texte trouvé, les autres formes de résultat n'ont rien à lire
        if not isinstance(resultat, RapidOCROutput) or resultat.boxes is None or resultat.txts is None:
            return []
        return placer(np.asarray(resultat.boxes, np.float64), resultat.txts, envers)


def placer(coins: NDArray[np.float64], textes: Sequence[str], envers: bool) -> list[Morceau]:
    """
    Remet la page droite, sans la relire.

    @param coins - quatre coins par morceau, en pixels
    @param textes - texte de chaque morceau
    @param envers - True si les morceaux étaient retournés
    @returns les morceaux, avec leur position sur la page droite
    """
    tailles = coins.max(1) - coins.min(1)
    x, y = coins[:, :, 0], coins[:, :, 1]
    # Des morceaux plus hauts que larges : la photo est couchée
    if 2 * int((tailles[:, 1] > tailles[:, 0]).sum()) > len(coins):
        x, y = y, -x
    if envers:
        x, y = -x, -y
    y = np.sort(y, axis=1)
    haut, bas = y[:, :2].mean(1), y[:, 2:].mean(1)
    return [
        Morceau(texte, float(gauche), float(milieu), float(hauteur))
        for texte, gauche, milieu, hauteur in zip(textes, x.min(1), (haut + bas) / 2, bas - haut, strict=True)
    ]


_moteur: Moteur | None = None
_VERROU = threading.Lock()


def obtenir_moteur() -> Moteur:
    """@returns le moteur, chargé à la première photo puis gardé : environ 500 Mo de mémoire"""
    global _moteur
    with _VERROU:
        if _moteur is None:
            _moteur = PPOCR()
        return _moteur


def verifier_modeles() -> None:
    """@throws ModeleRefuse au démarrage, plutôt qu'à la première photo d'un commerçant"""
    for fichier in (OCR_POSITION, OCR_LECTURE, OCR_SENS):
        verifier(fichier)
