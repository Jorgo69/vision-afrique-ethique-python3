"""
Le domaine n'importe que lui-même et la bibliothèque standard.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 14:00
@ Description: Protège l'indépendance du métier
"""
import ast
import sys
from pathlib import Path

import pytest

DOMAINE = Path(__file__).parents[2] / "cahier" / "domaine"


def imports_interdits(source: str) -> set[str]:
    """Renvoie les modules importés hors bibliothèque standard et hors domaine."""
    modules: set[str] = set()
    for noeud in ast.walk(ast.parse(source)):
        if isinstance(noeud, ast.Import):
            modules.update(alias.name for alias in noeud.names)
        elif isinstance(noeud, ast.ImportFrom):
            # level > 0 : import relatif, que le projet n'utilise pas dans le domaine
            modules.add("." * noeud.level + (noeud.module or ""))
    return {
        module
        for module in modules
        if module.split(".")[0] not in sys.stdlib_module_names
        and not module.startswith("cahier.domaine.")
    }


def test_domaine_isole() -> None:
    """Aucun fichier du domaine ne dépend de l'extérieur."""
    fichiers = sorted(DOMAINE.glob("**/*.py"))
    # Sans cette vérification, un dossier déplacé rendrait le test toujours vert
    assert len(fichiers) >= 3
    fautes = {f.name: imports_interdits(f.read_text(encoding="utf-8")) for f in fichiers}
    assert {nom: modules for nom, modules in fautes.items() if modules} == {}


@pytest.mark.parametrize(
    "source", ["import numpy", "from fastapi import APIRouter", "from core.config import settings", "from . import x"]
)
def test_import_exterieur_detecte(source: str) -> None:
    """Le contrôle repère bien un import interdit, même dans une fonction."""
    assert imports_interdits(source)
    assert imports_interdits(f"def f():\n    {source}")
