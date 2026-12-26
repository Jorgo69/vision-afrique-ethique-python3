"""
Recherche automatique de contre-exemples avec CrossHair.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 14:00
@ Description: Contrôle les contrats du domaine et prouve que l'outil détecte un bug
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RACINE = Path(__file__).parents[2]
DOMAINE = RACINE / "cahier" / "domaine"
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
    # Tout fichier qui porte un contrat est contrôlé, sans liste à tenir à jour
    fichiers = [f for f in sorted(DOMAINE.glob("*.py")) if "post: " in f.read_text(encoding="utf-8")]
    assert len(fichiers) >= 3

    # Deux processus au plus, pour ménager le PC
    with ThreadPoolExecutor(max_workers=2) as executeur:
        for resultat in executeur.map(crosshair, fichiers):
            assert (resultat.returncode, resultat.stdout) == (0, ""), resultat.stdout + resultat.stderr


def test_bug_volontaire_trouve(tmp_path: Path) -> None:
    """Un bug glissé dans une copie, pour une seule quantité, est trouvé."""
    source = (DOMAINE / "quantite.py").read_text(encoding="utf-8")
    assert source.count(PRODUIT_JUSTE) == 1
    copie = tmp_path / "quantite_fausse.py"
    copie.write_text(
        source.replace(PRODUIT_JUSTE, PRODUIT_JUSTE + " + (1000 if quantite.milliemes == 7000 else 0)"),
        encoding="utf-8",
    )
    resultat = crosshair(copie)
    assert resultat.returncode == 1, resultat.stdout + resultat.stderr
    assert "7000" in resultat.stdout
