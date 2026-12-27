"""
Sens de la tête d'après les points du visage (T-14).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 09:53
@ Description: Têtes simulées en volume, photos plates pivotées, points absurdes
"""
import cv2
import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from numpy.typing import NDArray

from bancs.visage.pose import photo_plate
from services.pose import Sens, rotation, sens

# Tête simple, vue de face, en millimètres : œil droit, œil gauche, nez, bouche droite, bouche gauche.
# x vers la droite de l'image, y vers le bas, z vers l'appareil. Seul le nez dépasse.
TETE = np.array([[-32, 0, 0], [32, 0, 0], [0, 38, 28], [-25, 70, 2], [25, 70, 2]], float)


def position(points: NDArray[np.float64]) -> NDArray[np.float32]:
    """@returns les 15 valeurs de YuNet pour ces cinq points"""
    valeurs = np.zeros(15, np.float32)
    valeurs[4:14] = points.reshape(-1)
    return valeurs


def tete(degres: float, penchee: float = 0, taille: float = 1) -> NDArray[np.float32]:
    """
    Projette une tête tournée.

    @param degres - positif : la personne tourne vers sa gauche, donc vers la droite de l'image
    @param penchee - tête penchée sur l'épaule, en degrés
    """
    a, p = np.radians(degres), np.radians(penchee)
    lacet = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    plat = (TETE @ lacet.T)[:, :2]
    tour = np.array([[np.cos(p), -np.sin(p)], [np.sin(p), np.cos(p)]])
    return position(plat @ tour.T * taille + 300)


@pytest.mark.parametrize(
    ("degres", "attendu"),
    [(0, Sens.FACE), (5, Sens.FACE), (-5, Sens.FACE), (40, Sens.GAUCHE), (-40, Sens.DROITE)],
)
@pytest.mark.parametrize("penchee", [-25, 0, 25])
@pytest.mark.parametrize("taille", [0.5, 4])
def test_sens_d_une_tete_en_volume(degres: float, attendu: Sens, penchee: float, taille: float) -> None:
    """Gauche et droite sont celles de la personne, quelle que soit la taille ou l'inclinaison."""
    assert sens(tete(degres, penchee, taille)) is attendu


def test_zone_refusee_entre_face_et_tourne() -> None:
    """À mi-chemin, l'API redemande au lieu de deviner."""
    vus = [sens(tete(d)) for d in range(0, 60)]
    premier, dernier = vus.index(None), len(vus) - 1 - vus[::-1].index(None)
    assert all(v is Sens.FACE for v in vus[:premier])
    assert all(v is None for v in vus[premier : dernier + 1])
    assert all(v is Sens.GAUCHE for v in vus[dernier + 1 :])
    assert dernier - premier >= 3


@given(
    degres=st.floats(-60, 60),
    axe=st.sampled_from(["vertical", "horizontal"]),
    penchee=st.floats(-30, 30),
)
def test_photo_plate_jamais_tournee(degres: float, axe: str, penchee: float) -> None:
    """Les points d'une feuille inclinée, sans relief, restent de face, même si la tête y est penchée."""
    plat = tete(0, penchee, 2)[4:14].reshape(5, 2).astype(float) - 50
    transformation = photo_plate(500, 500, degres, axe)
    points = cv2.perspectiveTransform(plat[None], transformation)[0]
    assert sens(position(points)) not in (Sens.GAUCHE, Sens.DROITE)


def test_miroir_inverse_les_cotes() -> None:
    """Une image en miroir échange gauche et droite : l'application ne doit pas en envoyer."""
    miroir = tete(40).copy()
    points = miroir[4:14].reshape(5, 2)
    points[:, 0] = 600 - points[:, 0]
    # Après un miroir, l'œil de gauche dans l'image devient le premier
    assert sens(position(points[[1, 0, 2, 4, 3]].astype(float))) is Sens.DROITE


@pytest.mark.parametrize(
    "points",
    [
        np.zeros((5, 2)),
        np.full((5, 2), np.nan),
        # Yeux et bouche alignés : un profil complet, ou une erreur de lecture
        np.array([[0, 0], [10, 0], [5, 0], [0, 0], [10, 0]], float),
    ],
)
def test_points_absurdes_sans_sens(points: NDArray[np.float64]) -> None:
    """Des points inutilisables ne donnent aucun sens, et aucune panne."""
    assert rotation(position(points)) is None
    assert sens(position(points)) is None
