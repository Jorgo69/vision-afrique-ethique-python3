"""
Donne l'adresse d'une demande telle que l'API la connaît (E-022).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 18:02
@ Description: Retire l'adresse sous laquelle l'API est servie, comme /api
"""
from collections.abc import Mapping
from typing import Any


def chemin(scope: Mapping[str, Any]) -> str:
    """
    Retire le début ajouté quand l'API est servie sous une autre application, ou derrière un intermédiaire.

    Sans cela, « /api/face/verifier » n'est plus reconnue, et ses limites ne s'appliquent plus.

    @returns l'adresse déclarée par l'API, par exemple « /face/verifier »
    """
    adresse, racine = str(scope["path"]), str(scope.get("root_path", "")).rstrip("/")
    if adresse == racine:
        return "/"
    return adresse.removeprefix(racine) if adresse.startswith(f"{racine}/") else adresse
