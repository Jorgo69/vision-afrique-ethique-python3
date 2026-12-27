"""
SFace et AuraFace derrière la même fonction.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 23:53
@ Description: Trouve le visage avec YuNet, le redresse, puis calcule son empreinte

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 08:58
"""
from typing import Protocol

import cv2
import numpy as np
import onnxruntime
from cv2.typing import MatLike
from numpy.typing import NDArray

from services.face_extractor import YuNetSFace
from services.modeles import SFACE, YUNET, Fichier, obtenir

# Licence Apache-2.0. Les autres fichiers de ce dépôt portent les noms de ceux d'InsightFace : ne pas les prendre
AURAFACE = Fichier(
    "auraface.onnx",
    "https://huggingface.co/fal/AuraFace-v1/resolve/main/glintr100.onnx",
    "a7933ea5330113b01c9b60351d8f4c33003f145d8470ac5f0e52ee2effe25c60",
)


class Moteur(Protocol):
    """Ce que le banc attend d'un modèle."""

    def mesurer(self, image: MatLike) -> NDArray[np.float32] | None:
        """@returns l'empreinte du visage le plus au centre, ou None sans visage"""
        ...


class SFace(YuNetSFace):
    """Le code de l'API, sans ses contrôles de qualité."""

    def __init__(self) -> None:
        """Télécharge les modèles s'ils manquent, puis les charge."""
        for fichier in (YUNET, SFACE):
            obtenir(fichier)
        super().__init__()

    def mesurer(self, image: MatLike) -> NDArray[np.float32] | None:
        """@returns l'empreinte du visage le plus au centre, ou None sans visage"""
        visages = self.detecter(image)
        if not visages:
            return None
        # Photos publiques : d'autres personnes sont visibles, la bonne est au centre
        centre = np.array([image.shape[1] / 2, image.shape[0] / 2])
        choisi = min(
            visages, key=lambda v: float(np.linalg.norm(v.position[:2] + v.position[2:4] / 2 - centre))
        )
        return self.empreinte(self.redresser(image, choisi))


class AuraFace(SFace):
    """Même recherche du visage, avec le modèle de fal pour l'empreinte."""

    def __init__(self) -> None:
        """Charge le modèle avec deux fils, pour laisser la moitié du processeur libre."""
        super().__init__()
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = onnxruntime.InferenceSession(
            str(obtenir(AURAFACE)), options, providers=["CPUExecutionProvider"]
        )

    def empreinte(self, redresse: MatLike) -> NDArray[np.float32]:
        """@returns 512 nombres"""
        # Préparation d'ArcFace : rouge en premier, valeurs entre -1 et 1
        entree = (cv2.cvtColor(redresse, cv2.COLOR_BGR2RGB).astype(np.float32) - 127.5) / 127.5
        sortie = self.session.run(None, {self.session.get_inputs()[0].name: entree.transpose(2, 0, 1)[None]})
        return np.array(sortie[0][0], np.float32)


MOTEURS: dict[str, type[SFace]] = {"sface": SFace, "auraface": AuraFace}
