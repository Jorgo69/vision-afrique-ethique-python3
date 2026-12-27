"""
Taux d'erreur d'un modèle de visage selon le seuil choisi.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 23:53
@ Description: Ressemblances, seuil, refus et marge d'incertitude
"""
import math
from collections.abc import Mapping, Sequence
from itertools import combinations
from typing import Any

import numpy as np
from numpy.typing import NDArray

type Vecteur = NDArray[np.floating[Any]]
# Photos de chaque personne. None : aucun visage trouvé sur la photo.
type Empreintes = Mapping[str, Sequence[Vecteur | None]]

# Plus bas score possible : une photo sans visage est toujours un refus
SANS_VISAGE = -1.0


def _unitaire(vecteur: Vecteur) -> Vecteur:
    """@returns le vecteur ramené à la longueur 1, pour ne comparer que sa direction"""
    return np.asarray(vecteur / np.linalg.norm(vecteur))


def ressemblances(empreintes: Empreintes) -> tuple[Vecteur, Vecteur]:
    """
    Compare les photos deux à deux.

    @param empreintes - empreintes de chaque personne
    @returns les scores d'une même personne (toutes ses paires), puis ceux de personnes différentes
        (première photo de chacune, pour que les personnes très photographiées ne comptent pas plus)
    """
    memes: list[float] = []
    premieres: list[Vecteur] = []
    for photos in empreintes.values():
        unitaires = [None if photo is None else _unitaire(photo) for photo in photos]
        for une, autre in combinations(unitaires, 2):
            memes.append(SANS_VISAGE if une is None or autre is None else float(une @ autre))
        if unitaires and unitaires[0] is not None:
            premieres.append(unitaires[0])

    if len(premieres) < 2:
        return np.array(memes), np.array([])
    tableau = np.stack(premieres)
    # Moitié haute seulement : chaque paire une fois, sans se comparer à soi-même
    return np.array(memes), (tableau @ tableau.T)[np.triu_indices(len(premieres), k=1)]


def taux_acceptes(scores: Vecteur, seuil: float) -> float:
    """@returns la part des scores qui atteignent le seuil"""
    return float(np.mean(scores >= seuil))


def refus(memes: Vecteur, seuil: float) -> tuple[int, int]:
    """@returns le nombre de paires d'une même personne refusées, et le nombre de paires"""
    return int(np.sum(memes < seuil)), len(memes)


def seuil_pour(autres: Vecteur, taux_max: float) -> float:
    """
    Cherche le plus petit seuil qui n'accepte pas trop de personnes différentes.

    @param autres - scores entre personnes différentes
    @param taux_max - part acceptée au plus, par exemple 0,001
    @returns le seuil
    """
    decroissants = np.sort(autres)[::-1]
    permis = math.floor(taux_max * len(decroissants))
    # Division puis produit peuvent arrondir vers le haut : revérifier le compte
    if permis / len(decroissants) > taux_max:
        permis -= 1
    if permis >= len(decroissants):
        return float(decroissants[-1])
    # Juste au-dessus du premier score à refuser : ses égaux sont refusés avec lui
    return float(np.nextafter(decroissants[permis], np.inf))


def marge(erreurs: int, paires: int) -> tuple[float, float]:
    """
    Calcule l'intervalle de Wilson à 95 %, fiable même avec peu d'erreurs.

    @returns les taux le plus bas et le plus haut compatibles avec la mesure
    @throws ValueError s'il n'y a aucune paire
    """
    if paires < 1:
        raise ValueError("Il faut au moins une paire")
    z = 1.959964
    taux, carre = erreurs / paires, z * z / paires
    centre = (taux + carre / 2) / (1 + carre)
    ecart = z * math.sqrt(taux * (1 - taux) / paires + carre / (4 * paires)) / (1 + carre)
    return max(0.0, centre - ecart), min(1.0, centre + ecart)
