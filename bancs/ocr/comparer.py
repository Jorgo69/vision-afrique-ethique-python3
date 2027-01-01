"""
Compare les moteurs OCR sur un dossier de pages.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:34
@ Description: N'affiche que des chiffres : les textes lus restent dans donnees-privees

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:41

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 15:11
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from bancs.ocr.lire import MOTEURS
from bancs.ocr.mesures import Mesure, mesurer
from bancs.ocr.vlm import MODELES_VLM
from cahier.lecture.chiffres import corriger_chiffres

RACINE = Path(__file__).parents[2]
RESULTATS = RACINE / "donnees-privees" / "resultats"
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
# Trop lent sur ce PC pour être lancé par défaut (D-028)
LENTS = {"ppocr-v6-moyen"}


def _pourcent(taux: float | None) -> str:
    """
    @param taux - proportion, ou None si elle n'a pas de sens
    @returns le texte à afficher
    """
    return "-" if taux is None else f"{100 * taux:.1f} %"


def _ligne(nom: str, brut: Mesure, corrige: Mesure, secondes: float, memoire: str) -> str:
    """
    @param nom - moteur ou page
    @param brut - mesure du texte tel que lu
    @param corrige - mesure après correction des chiffres
    @param secondes - durée par page
    @param memoire - mémoire maximale, déjà mise en forme
    @returns une ligne du tableau
    """
    return (
        f"| {nom} | {_pourcent(brut.taux_montants)} ({brut.montants_lus}/{brut.montants}) "
        f"| {_pourcent(corrige.taux_montants)} | {corrige.montants_inventes} "
        f"| {_pourcent(corrige.taux_erreur_caracteres)} | {secondes:.1f} s | {memoire} |"
    )


def _lancer(moteur: str, images: list[Path], sortie: Path) -> bool:
    """
    Fait lire toutes les pages à un moteur, dans son propre processus.

    @param moteur - moteur à lancer
    @param images - pages à lire
    @param sortie - fichier de résultats
    @returns False si le moteur a échoué, après avoir affiché l'erreur
    """
    # Les moteurs passent l'un après l'autre : deux ensemble fausseraient les temps
    processus = subprocess.run(  # noqa: S603 (commande fixe)
        [sys.executable, "-m", "bancs.ocr.lire", moteur, str(sortie), *map(str, images)],
        cwd=RACINE,
        capture_output=True,
        text=True,
        check=False,
    )
    if processus.returncode != 0:
        print(f"| {moteur} | échec | | | | | |\n{processus.stderr[-600:]}")
    return processus.returncode == 0


def comparer(dossier: Path, moteurs: list[str], detail: bool, relire: bool) -> int:
    """
    Lance chaque moteur puis affiche le tableau.

    @param dossier - pages, chacune avec un .txt du même nom contenant la vérité
    @param moteurs - moteurs à comparer
    @param detail - ajoute les résultats page par page
    @param relire - False pour renoter les dernières lectures sans relancer l'OCR
    @returns 0 si tout s'est bien passé, 1 sinon
    """
    images = sorted(p for p in dossier.iterdir() if p.suffix.lower() in EXTENSIONS)
    verites = {p.name: p.with_suffix(".txt") for p in images}
    oubliees = [nom for nom, verite in verites.items() if not verite.exists()]
    # Sans vérité, une page ne peut pas être notée : le dire plutôt que l'ignorer en silence
    if oubliees:
        print("Pages non notées, fichier .txt absent :", ", ".join(oubliees))
    images = [p for p in images if p.name not in oubliees]
    if not images:
        print(f"Aucune page à comparer dans {dossier}")
        return 1

    # Afficher chaque ligne dès qu'elle est prête, même si la sortie est redirigée
    sys.stdout.reconfigure(line_buffering=True)
    RESULTATS.mkdir(parents=True, exist_ok=True)
    print(f"{len(images)} pages de {dossier.name}\n")
    print("| Moteur | Montants exacts | Après correction | Inventés après correction | Erreurs de caractères | Temps par page | Mémoire |")
    print("|---|---|---|---|---|---|---|")
    code = 0
    for moteur in moteurs:
        sortie = RESULTATS / f"{dossier.name}-{moteur}.json"
        if relire and not _lancer(moteur, images, sortie):
            code = 1
            continue
        resultat = json.loads(sortie.read_text(encoding="utf-8"))
        brut, corrige, lignes = Mesure(), Mesure(), []
        for nom, page in resultat["pages"].items():
            verite = verites[nom].read_text(encoding="utf-8")
            avant, apres = mesurer(verite, page["texte"]), mesurer(verite, corriger_chiffres(page["texte"]))
            brut, corrige = brut + avant, corrige + apres
            lignes.append(_ligne(f"  {nom}", avant, apres, page["secondes"], ""))
        temps = sum(p["secondes"] for p in resultat["pages"].values()) / len(images)
        print(_ligne(f"**{moteur}**", brut, corrige, temps, f"{resultat['memoire_mo']} Mo"))
        if detail:
            print("\n".join(lignes))
    return code


if __name__ == "__main__":
    analyseur = argparse.ArgumentParser(description="Compare les OCR sur des pages de cahier")
    analyseur.add_argument("dossier", nargs="?", type=Path, default=RACINE / "donnees-privees" / "cahiers")
    analyseur.add_argument("--moteur", action="append", choices=[*MOTEURS, *MODELES_VLM], help="un seul moteur, répétable")
    analyseur.add_argument("--detail", action="store_true", help="résultats page par page")
    analyseur.add_argument("--sans-relire", action="store_true", help="renote les dernières lectures")
    options = analyseur.parse_args()
    if not options.dossier.is_dir():
        raise SystemExit(f"Dossier introuvable : {options.dossier}")
    choisis = options.moteur or [m for m in MOTEURS if m not in LENTS]
    raise SystemExit(comparer(options.dossier.resolve(), choisis, options.detail, not options.sans_relire))
