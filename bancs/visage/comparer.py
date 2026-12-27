"""
Mesure un modèle sur un dossier de photos : un sous-dossier par personne.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 23:53
@ Description: Seuil choisi sur une moitié des personnes, vérifié sur l'autre moitié

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 08:58
"""
import argparse
import resource
import time
from pathlib import Path

import cv2
import numpy as np

from bancs.visage.mesures import Empreintes, Vecteur, marge, refus, ressemblances, seuil_pour, taux_acceptes
from bancs.visage.moteurs import MOTEURS, Moteur

# Barres fixées avant la mesure (D-044)
AUTRE_ACCEPTEE_MAX = 0.001
MEME_REFUSEE_MAX = 0.05
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def personnes(dossier: Path, photos: int, maximum: int) -> list[list[Path]]:
    """
    Liste les photos des personnes qui en ont au moins deux.

    @param dossier - un sous-dossier par personne
    @param photos - photos gardées par personne
    @param maximum - nombre de personnes, prises à intervalles réguliers dans l'ordre alphabétique
    @returns les photos, sans les noms, qui ne doivent apparaître nulle part
    """
    groupes = [
        sorted(p for p in personne.iterdir() if p.suffix.lower() in EXTENSIONS)[:photos]
        for personne in sorted(dossier.iterdir())
        if personne.is_dir()
    ]
    groupes = [groupe for groupe in groupes if len(groupe) >= 2]
    if len(groupes) > maximum:
        groupes = [groupes[i * len(groupes) // maximum] for i in range(maximum)]
    return groupes


def calculer(moteur: Moteur, groupes: list[list[Path]]) -> tuple[Empreintes, float]:
    """@returns les empreintes, et la durée moyenne par photo en millisecondes"""
    empreintes: dict[str, list[Vecteur | None]] = {}
    duree, nombre = 0.0, 0
    for numero, groupe in enumerate(groupes):
        empreintes[str(numero)] = []
        for chemin in groupe:
            image = cv2.imread(str(chemin))
            debut = time.perf_counter()
            empreintes[str(numero)].append(None if image is None else moteur.mesurer(image))
            duree += time.perf_counter() - debut
            nombre += 1
    return empreintes, 1000 * duree / nombre


def rapport(empreintes: Empreintes, seuil_impose: float | None) -> list[str]:
    """
    Choisit le seuil sur la moitié des personnes, et mesure les erreurs sur l'autre.

    @param empreintes - empreintes de chaque personne
    @param seuil_impose - seuil déjà choisi ailleurs, à vérifier sur ces photos
    @returns les lignes à afficher
    """
    cles = list(empreintes)
    # Mesurer sur les personnes qui ont servi à régler le seuil donnerait un résultat flatteur
    reglage = {c: empreintes[c] for c in cles[::2]}
    controle = empreintes if seuil_impose is not None else {c: empreintes[c] for c in cles[1::2]}
    seuil = seuil_impose if seuil_impose is not None else seuil_pour(ressemblances(reglage)[1], AUTRE_ACCEPTEE_MAX)

    memes, autres = ressemblances(controle)
    refusees, paires = refus(memes, seuil)
    bas, haut = marge(refusees, paires)
    acceptees = taux_acceptes(autres, seuil)
    sans_visage = sum(e is None for photos in empreintes.values() for e in photos)
    return [
        f"personnes : {len(empreintes)}, photos sans visage trouvé : {sans_visage}",
        f"seuil : {seuil:.3f}",
        f"même personne refusée : {refusees} sur {paires}, soit {refusees / paires:.2%} (entre {bas:.2%} et {haut:.2%})",
        f"autre personne acceptée : {int(np.sum(autres >= seuil))} sur {len(autres)}, soit {acceptees:.3%}",
        "barres atteintes : " + ("oui" if refusees / paires <= MEME_REFUSEE_MAX and acceptees <= AUTRE_ACCEPTEE_MAX else "non"),
    ]


def main() -> None:
    """Lit les options, mesure et affiche le résultat, sans aucun nom."""
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("dossier", type=Path)
    options.add_argument("--moteur", choices=sorted(MOTEURS), required=True)
    options.add_argument("--photos", type=int, default=2, help="photos par personne")
    options.add_argument("--personnes", type=int, default=100_000, help="nombre de personnes au plus")
    options.add_argument("--seuil", type=float, help="vérifier ce seuil au lieu d'en chercher un")
    choix = options.parse_args()

    empreintes, duree = calculer(MOTEURS[choix.moteur](), personnes(choix.dossier, choix.photos, choix.personnes))
    print(f"== {choix.moteur} : {duree:.0f} ms par photo, mémoire {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024} Mo")
    print("\n".join(rapport(empreintes, choix.seuil)))


if __name__ == "__main__":
    main()
