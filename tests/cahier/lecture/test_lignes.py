"""
Morceaux de texte remis en lignes, photo droite, couchée ou à l'envers.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:53
@ Description: Positions connues, sans moteur
"""
import numpy as np
import pytest

from cahier.lecture.lignes import Morceau, assembler
from cahier.lecture.moteur import placer


def test_assemblage_des_lignes() -> None:
    """Des mots donnés dans le désordre, sur des lignes un peu penchées, retrouvent leur ordre."""
    mots = [Morceau("30000", 200, 14, 20), Morceau("huile", 0, 50, 20), Morceau("riz", 0, 10, 20), Morceau("5000", 200, 56, 20)]
    assert assembler(mots) == "riz 30000\nhuile 5000"
    assert assembler([]) == ""


# Deux lignes de deux morceaux, sur une page de 400 x 300 : (x, y) des coins opposés
MORCEAUX = {"riz": (10, 10, 110, 40), "30 000": (200, 12, 330, 44), "huile": (10, 100, 130, 130), "5 000": (200, 104, 300, 132)}


@pytest.mark.parametrize("quarts", range(4))
def test_page_remise_droite(quarts: int) -> None:
    """Quel que soit le sens de la photo, les lignes et leur ordre sont les mêmes."""
    coins = np.array([[(a, b), (c, b), (c, d), (a, d)] for a, b, c, d in MORCEAUX.values()], np.float64)
    for _ in range(quarts):
        # Un quart de tour vers la droite, page de 400 de haut au plus
        coins = np.stack([400 - coins[:, :, 1], coins[:, :, 0]], axis=2)
    # RapidOCR redresse un morceau vertical vers la gauche : il le trouve à l'envers dans deux cas sur quatre
    droites = placer(coins, list(MORCEAUX), envers=quarts in (2, 3))
    assert assembler(droites) == "riz 30 000\nhuile 5 000"
    assert all(20 <= m.hauteur <= 40 for m in droites)
