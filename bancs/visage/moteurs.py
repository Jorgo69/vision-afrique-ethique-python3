"""
SFace et AuraFace derrière la même fonction.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 23:53
@ Description: Trouve le visage avec YuNet, le redresse, puis calcule son empreinte
"""
from typing import Protocol

import cv2
import numpy as np
import onnxruntime
from cv2.typing import MatLike
from numpy.typing import NDArray

from bancs.visage.modeles import AURAFACE, SFACE, YUNET, obtenir

# YuNet trouve mal les visages de plus de 300 pixels : réduire les grandes photos
COTE_MAX = 640
CONFIANCE = 0.7


class Moteur(Protocol):
    """Ce que le banc attend d'un modèle."""

    def empreinte(self, image: MatLike) -> NDArray[np.float32] | None:
        """@returns l'empreinte du visage le plus au centre, ou None sans visage"""
        ...


class _Detection:
    """Trouve et redresse le visage, de la même façon pour les deux modèles."""

    def __init__(self) -> None:
        """Charge YuNet, et SFace qui fournit aussi le redressement."""
        self.yunet = cv2.FaceDetectorYN.create(str(obtenir(YUNET)), "", (320, 320), CONFIANCE)
        self.sface = cv2.FaceRecognizerSF.create(str(obtenir(SFACE)), "")

    def visage(self, image: MatLike) -> MatLike | None:
        """@returns le visage redressé en 112 x 112, ou None"""
        hauteur, largeur = image.shape[:2]
        facteur = min(1.0, COTE_MAX / max(hauteur, largeur))
        if facteur < 1:
            image = cv2.resize(image, None, fx=facteur, fy=facteur, interpolation=cv2.INTER_AREA)
            hauteur, largeur = image.shape[:2]
        self.yunet.setInputSize((largeur, hauteur))
        _, visages = self.yunet.detect(image)
        if visages is None:
            return None
        # Des passants peuvent être visibles : la personne photographiée est au centre
        centre = np.array([largeur / 2, hauteur / 2])
        choisi = min(visages, key=lambda v: float(np.linalg.norm(v[:2] + v[2:4] / 2 - centre)))
        redresse: MatLike = self.sface.alignCrop(image, choisi)
        return redresse


class SFace(_Detection):
    """Modèle léger d'OpenCV Zoo."""

    def empreinte(self, image: MatLike) -> NDArray[np.float32] | None:
        """@returns 128 nombres, ou None sans visage"""
        visage = self.visage(image)
        return None if visage is None else np.array(self.sface.feature(visage)[0], np.float32)


class AuraFace(_Detection):
    """Modèle plus lourd, publié par fal."""

    def __init__(self) -> None:
        """Charge le modèle avec deux fils, pour laisser la moitié du processeur libre."""
        super().__init__()
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = onnxruntime.InferenceSession(
            str(obtenir(AURAFACE)), options, providers=["CPUExecutionProvider"]
        )

    def empreinte(self, image: MatLike) -> NDArray[np.float32] | None:
        """@returns 512 nombres, ou None sans visage"""
        visage = self.visage(image)
        if visage is None:
            return None
        # Préparation d'ArcFace : rouge en premier, valeurs entre -1 et 1
        entree = (visage[:, :, ::-1].astype(np.float32) - 127.5) / 127.5
        sortie = self.session.run(None, {self.session.get_inputs()[0].name: entree.transpose(2, 0, 1)[None]})
        return np.array(sortie[0][0], np.float32)


MOTEURS: dict[str, type[SFace] | type[AuraFace]] = {"sface": SFace, "auraface": AuraFace}
