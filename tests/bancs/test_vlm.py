"""
Nettoyage de la réponse des modèles qui lisent une page entière.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 15:11
@ Description: Garde tout le texte écrit, et rien d'autre
"""
import pytest

from bancs.ocr.vlm import nettoyer


@pytest.mark.parametrize(
    ("recu", "attendu"),
    [
        ('<block label="text" box="1 2 3 4">Awa 3 savon</block>\n<block label="text" box="1 2 3 4">Koffi</block>', "Awa 3 savon\n\nKoffi"),
        ("<table><tr><td>Awa</td><td>1 500</td></tr><tr><td>Koffi</td><td>200</td></tr></table>", "Awa 1 500 \nKoffi 200"),
        ("<desc>Une photo de 3 sacs</desc>Riz", "Riz"),
        ("# Ventes\n**Total** 5 000", "Ventes\nTotal 5 000"),
        ("3 < 5 et 7 > 2", "3 < 5 et 7 > 2"),
    ],
)
def test_nettoyer(recu: str, attendu: str) -> None:
    """Les balises partent, les sommes restent."""
    assert nettoyer(recu) == attendu
