"""
Installe les modèles selon les moyens de la machine : python -m services.installer

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 16:55
@ Description: Se relance pour changer de modèle, sans toucher au code (D-066)
"""
import argparse
import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

from services import modeles
from services.choix_lecture import BESOINS, Lecture, installer, lecture_choisie, precis_possible
from services.modeles import VISAGE, ModeleRefuse, obtenir

_CGROUP = Path("/sys/fs/cgroup")


@dataclass(frozen=True, slots=True)
class Machine:
    """Ce dont l'API dispose vraiment, limites de Docker comprises."""

    memoire_mo: int
    processeurs: int
    disque_mo: int


def _limite(nom: str) -> list[str]:
    """@returns les valeurs d'une limite de Docker, vide s'il n'y en a pas"""
    try:
        return [v for v in (_CGROUP / nom).read_text().split() if v != "max"]
    except OSError:
        return []


def machine() -> Machine:
    """@returns la mémoire, les processeurs et la place libre"""
    memoire = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    if limite := _limite("memory.max"):
        memoire = min(memoire, int(limite[0]))
    processeurs = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1
    # Temps permis, puis période : « 200000 100000 » veut dire deux processeurs
    if len(quota := _limite("cpu.max")) == 2:
        processeurs = min(processeurs, max(1, int(quota[0]) // int(quota[1])))
    modeles.DOSSIER.mkdir(parents=True, exist_ok=True)
    return Machine(memoire // 1024**2, processeurs, shutil.disk_usage(modeles.DOSSIER).free // 1024**2)


def obstacles(choix: Lecture, ici: Machine) -> list[str]:
    """@returns ce qui empêche ce choix de bien marcher ici, vide si tout va"""
    besoin = BESOINS[choix]
    manques = []
    if choix is Lecture.PRECIS and not precis_possible():
        manques.append("le modèle précis demande Linux sur un processeur x86_64")
    if ici.memoire_mo < besoin.memoire_mo:
        manques.append(f"il faut {besoin.memoire_mo} Mo de mémoire, et il y en a {ici.memoire_mo}")
    if ici.disque_mo < besoin.disque_mo and lecture_choisie() is not choix:
        manques.append(f"il faut {besoin.disque_mo} Mo de disque, et il en reste {ici.disque_mo}")
    return manques


def conseil(ici: Machine) -> Lecture:
    """@returns le meilleur choix qui marche sur cette machine"""
    return Lecture.LEGER if obstacles(Lecture.PRECIS, ici) else Lecture.PRECIS


def presenter(ici: Machine) -> str:
    """@returns les choix, leurs besoins et le conseil"""
    lignes = [f"Cette machine : {ici.memoire_mo} Mo de mémoire, {ici.processeurs} processeur(s), {ici.disque_mo} Mo libres", ""]
    for choix, besoin in BESOINS.items():
        notes = [n for n, oui in (("conseillé ici", choix is conseil(ici)), ("installé", choix is lecture_choisie())) if oui]
        lignes += [
            f"{choix}{f' ({', '.join(notes)})' if notes else ''}",
            f"    {besoin.qualite}, {besoin.attente}",
            f"    demande {besoin.memoire_mo} Mo de mémoire et {besoin.disque_mo} Mo de disque",
        ]
    return "\n".join(lignes)


def demander(propose: Lecture) -> Lecture:
    """@returns la réponse tapée, ou le conseil si l'on appuie sur Entrée"""
    while True:
        reponse = input(f"\nQuel modèle de lecture ? [{propose}] ").strip().lower() or propose
        if reponse in set(Lecture):
            return Lecture(reponse)
        print(f"Réponses possibles : {', '.join(Lecture)}")


def main(arguments: list[str]) -> int:
    """@returns 0 si tout est installé, 1 sinon"""
    analyseur = argparse.ArgumentParser(prog="python -m services.installer", description="Installe les modèles, ou en change")
    analyseur.add_argument("--lecture", choices=list(Lecture), help="modèle de lecture, sans poser de question")
    analyseur.add_argument("--liste", action="store_true", help="montre les choix, sans rien installer")
    analyseur.add_argument("--forcer", action="store_true", help="installe même si la machine paraît trop petite")
    options = analyseur.parse_args(arguments)

    ici = machine()
    try:
        print(presenter(ici))
        if options.liste:
            return 0
        # Sans personne au clavier, comme dans Docker, ne jamais changer de modèle tout seul
        choix = Lecture(options.lecture) if options.lecture else demander(conseil(ici)) if sys.stdin.isatty() else lecture_choisie()
        if (manques := obstacles(choix, ici)) and not options.forcer:
            print(f"\n{choix} n'est pas installé : {' ; '.join(manques)}. --forcer pour passer outre.")
            return 1
        print(f"\nInstallation : visage, puis lecture {choix}…", flush=True)
        for fichier in VISAGE:
            obtenir(fichier)
        installer(choix)
    except (ModeleRefuse, OSError) as e:
        print(f"\nInstallation arrêtée, rien n'est changé : {e}")
        return 1
    print("Prêt. Redémarrez l'API si elle tourne.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
