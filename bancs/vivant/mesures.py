"""
Compte les attaques acceptées et les vraies personnes refusées, par type.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:05
@ Description: Taux, marges et barres de D-051
"""
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from bancs.visage.mesures import marge

ACCEPTE = "ACCEPTÉ"
# Barres fixées avant la mesure (D-051) : essais attendus, et taux d'erreur permis
ESSAIS_MIN = 60
REFUS_MAX = 0.10
ATTAQUES_SANS_ERREUR = ("papier", "ecran")
NOMS = {
    "vraie": "vraie personne refusée",
    "papier": "photo imprimée acceptée",
    "ecran": "photo sur un écran acceptée",
    "video": "vidéo sur un écran acceptée",
}


@dataclass(frozen=True)
class Resultat:
    """Ce que l'API répondrait à un essai."""

    type: str
    # ACCEPTE, ou le code du refus
    reponse: str


def erreurs(resultats: Sequence[Resultat], type_: str) -> tuple[int, int]:
    """
    Compte les erreurs d'un type d'essai.

    @returns le nombre d'erreurs et le nombre d'essais. Une erreur est un refus pour une vraie
        personne, et une acceptation pour une attaque
    """
    reponses = [r.reponse == ACCEPTE for r in resultats if r.type == type_]
    return sum(accepte != (type_ == "vraie") for accepte in reponses), len(reponses)


def barre(type_: str, nombre: int, total: int) -> str:
    """@returns si la barre de D-051 est tenue, ou pourquoi on ne peut pas le dire"""
    if type_ not in ("vraie", *ATTAQUES_SANS_ERREUR):
        return "sans barre"
    tenue = nombre / total <= REFUS_MAX if type_ == "vraie" else nombre == 0
    if not tenue:
        return "barre NON tenue"
    # Peu d'essais sans erreur ne prouvent rien : ne pas annoncer une réussite
    return "barre tenue" if total >= ESSAIS_MIN else f"pas assez d'essais : {total} sur {ESSAIS_MIN}"


def rapport(resultats: Sequence[Resultat]) -> list[str]:
    """
    Résume les essais, un type par ligne, avec la marge d'incertitude.

    @returns les lignes à afficher, sans aucun code de personne
    """
    lignes = []
    for type_, nom in NOMS.items():
        nombre, total = erreurs(resultats, type_)
        if not total:
            lignes.append(f"{nom} : aucun essai")
            continue
        bas, haut = marge(nombre, total)
        lignes.append(
            f"{nom} : {nombre} sur {total}, soit {nombre / total:.1%} "
            f"(entre {bas:.1%} et {haut:.1%}) : {barre(type_, nombre, total)}"
        )
        refus = Counter(r.reponse for r in resultats if r.type == type_ and r.reponse != ACCEPTE)
        lignes += [f"    {code} : {n}" for code, n in refus.most_common()]
    return lignes
