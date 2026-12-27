"""
Choisit et vérifie les limites du sens de la tête (T-14, D-052).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 09:53
@ Description: Vraies photos LFW et photos plates inclinées, sur deux moitiés de personnes
"""
import argparse
from pathlib import Path

import cv2
import numpy as np
from cv2.typing import MatLike
from numpy.typing import NDArray

from bancs.visage.comparer import personnes
from bancs.visage.mesures import marge
from bancs.visage.moteurs import SFace
from services.pose import FACE_MAX, TOURNE_MIN, rotation

# Inclinaisons simulées, en degrés. Au-delà de 60, YuNet ne trouve presque plus de visage
INCLINAISONS = (-60, -45, -30, 30, 45, 60)


def photo_plate(largeur: int, hauteur: int, degres: float, axe: str) -> NDArray[np.float32]:
    """
    Calcule comment une feuille inclinée apparaît devant l'appareil.

    @param largeur, hauteur - taille de la photo en pixels
    @param degres - inclinaison
    @param axe - « vertical » : la feuille pivote comme une porte. « horizontal » : comme un livre
    @returns la transformation 3 x 3 de l'image d'origine vers l'image vue
    """
    a, distance = np.radians(degres), 1.5 * largeur
    demi_l, demi_h = largeur / 2, hauteur / 2
    coins = np.array([[-demi_l, -demi_h, 0], [demi_l, -demi_h, 0], [demi_l, demi_h, 0], [-demi_l, demi_h, 0]])
    if axe == "vertical":
        tour = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    else:
        tour = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    vus = coins @ tour.T
    # Reculer un peu la feuille, pour qu'un bord rapproché reste dans l'image
    vus[:, 2] += distance * 1.3
    centre = np.array([demi_l, demi_h])
    ecran = vus[:, :2] / vus[:, 2:] * distance + centre
    transformation = cv2.getPerspectiveTransform(
        (coins[:, :2] + centre).astype(np.float32), ecran.astype(np.float32)
    )
    return np.asarray(transformation, np.float32)


def ecart(moteur: SFace, image: MatLike) -> float | None:
    """@returns la rotation lue sur le visage le plus au centre, ou None"""
    visages = moteur.detecter(image)
    if not visages:
        return None
    centre = np.array([image.shape[1] / 2, image.shape[0] / 2])
    choisi = min(visages, key=lambda v: float(np.linalg.norm(v.position[:2] + v.position[2:4] / 2 - centre)))
    return rotation(choisi.position)


def mesurer(moteur: SFace, chemins: list[Path]) -> tuple[list[float], list[tuple[float, list[float]]]]:
    """
    Lit la rotation des photos telles quelles, puis des mêmes photos imprimées et inclinées.

    @returns les vraies rotations, et pour chaque photo sa rotation puis celles de ses inclinaisons
    """
    vraies: list[float] = []
    plates: list[tuple[float, list[float]]] = []
    for chemin in chemins:
        image = cv2.imread(str(chemin))
        depart = None if image is None else ecart(moteur, image)
        if image is None or depart is None:
            continue
        vraies.append(depart)
        hauteur, largeur = image.shape[:2]
        vues = [
            ecart(moteur, cv2.warpPerspective(image, photo_plate(largeur, hauteur, d, axe), (largeur, hauteur)))
            for d in INCLINAISONS
            for axe in ("vertical", "horizontal")
        ]
        plates.append((depart, [v for v in vues if v is not None]))
    return vraies, plates


def resume(vraies: list[float], plates: list[tuple[float, list[float]]], face: float, tourne: float) -> list[str]:
    """
    Compte ce que ces limites laissent passer.

    @param face, tourne - limites à essayer
    @returns les lignes à afficher
    """
    sens = np.abs(vraies)
    # Une attaque commence par une photo de face : le premier ordre l'exige toujours
    de_face = [np.array(vues) for depart, vues in plates if abs(depart) <= face]
    vues = np.concatenate(de_face)
    trompees = int(np.sum(np.abs(vues) >= tourne))
    # Le défi demande les deux côtés : une même photo devrait tromper à gauche et à droite
    deux_cotes = sum(bool((v >= tourne).any() and (v <= -tourne).any()) for v in de_face)
    bas, haut = marge(deux_cotes, len(de_face))
    return [
        f"limites : de face jusqu'à {face:.2f}, tourné à partir de {tourne:.2f}",
        f"vraies photos : {np.mean(sens <= face):.1%} de face, {np.mean((sens > face) & (sens < tourne)):.1%} "
        f"entre les deux, {np.mean(sens >= tourne):.1%} tournées, sur {len(sens)}",
        f"photo plate lue comme tournée : {trompees} vues sur {len(vues)}, soit {trompees / len(vues):.2%}",
        f"photo plate qui trompe des deux côtés : {deux_cotes} sur {len(de_face)} (entre {bas:.2%} et {haut:.2%})",
    ]


def main() -> None:
    """Essaie plusieurs limites sur une moitié des personnes, vérifie celles de l'API sur l'autre."""
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("dossier", type=Path)
    options.add_argument("--personnes", type=int, default=600, help="nombre de personnes au plus")
    choix = options.parse_args()

    moteur = SFace()
    chemins = [groupe[0] for groupe in personnes(choix.dossier, 2, choix.personnes)]
    print("== réglage, première moitié")
    reglage = mesurer(moteur, chemins[::2])
    for face, tourne in ((0.10, 0.25), (0.13, 0.25), (0.13, 0.30), (0.15, 0.30), (0.15, 0.35)):
        print("\n".join(resume(*reglage, face, tourne)))
    print("== vérification, autre moitié, limites de l'API")
    print("\n".join(resume(*mesurer(moteur, chemins[1::2]), FACE_MAX, TOURNE_MIN)))


if __name__ == "__main__":
    main()
