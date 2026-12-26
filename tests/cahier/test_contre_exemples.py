"""
Recherche automatique de contre-exemples avec CrossHair.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 14:00
@ Description: Contrôle les contrats du domaine et prouve que l'outil détecte un bug
"""
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).parents[2]
PRODUIT_JUSTE = "produit = quantite.milliemes * prix.francs"


def crosshair(*fichiers: Path) -> subprocess.CompletedProcess[str]:
    """Lance CrossHair avec un temps limité par contrat."""
    return subprocess.run(
        [sys.executable, "-m", "crosshair", "check", "--per_condition_timeout", "5", *map(str, fichiers)],
        cwd=RACINE,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


def test_aucun_contre_exemple() -> None:
    """Aucun contrat du domaine n'est mis en défaut dans le temps imparti."""
    resultat = crosshair(RACINE / "cahier" / "domaine" / "montant.py", RACINE / "cahier" / "domaine" / "quantite.py")
    assert (resultat.returncode, resultat.stdout) == (0, ""), resultat.stdout + resultat.stderr


def test_bug_volontaire_trouve(tmp_path: Path) -> None:
    """Un bug glissé dans une copie, pour une seule quantité, est trouvé."""
    source = (RACINE / "cahier" / "domaine" / "quantite.py").read_text(encoding="utf-8")
    assert source.count(PRODUIT_JUSTE) == 1
    copie = tmp_path / "quantite_fausse.py"
    copie.write_text(
        source.replace(PRODUIT_JUSTE, PRODUIT_JUSTE + " + (1000 if quantite.milliemes == 7000 else 0)"),
        encoding="utf-8",
    )
    resultat = crosshair(copie)
    assert resultat.returncode == 1, resultat.stdout + resultat.stderr
    assert "7000" in resultat.stdout
