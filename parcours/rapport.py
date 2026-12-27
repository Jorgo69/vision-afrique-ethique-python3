"""
Dit où les gens s'arrêtent. À lancer sur le serveur, aucune route ne le donne.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:34
@ Description: python -m parcours.rapport
"""
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from statistics import median

from cahier.stockage.base import preparer
from core.config import settings
from parcours.evenements import Etape, Evenement, Resultat
from parcours.stockage import effacer_anciens, minute_actuelle, relire

# Sans rien faire pendant ce temps, la personne est partie : la suite est une autre visite
PAUSE = 30


@dataclass(frozen=True, slots=True)
class Passage:
    """D'une étape à la suivante, dans la même visite."""

    depuis: Etape
    vers: Etape
    fois: int
    delai: float


@dataclass(frozen=True, slots=True)
class LigneEtape:
    """Résultats d'une étape."""

    etape: Etape
    appareils: int
    resultats: Counter[Resultat]


@dataclass(frozen=True, slots=True)
class Rapport:
    """Parcours de tous les appareils, sans en désigner aucun."""

    appareils: int
    visites: int
    en_cours: int
    etapes: list[LigneEtape]
    # Dernière étape des visites terminées, la plus fréquente d'abord
    departs: list[tuple[Etape, int]]
    passages: list[Passage]


def visites(evenements: Sequence[Evenement]) -> list[list[Evenement]]:
    """
    Découpe les étapes en visites.

    @param evenements - triés par appareil puis par heure
    @returns une liste d'étapes par visite
    """
    resultat: list[list[Evenement]] = []
    for e in evenements:
        precedent = resultat[-1][-1] if resultat else None
        if precedent and precedent.appareil == e.appareil and e.minute - precedent.minute <= PAUSE:
            resultat[-1].append(e)
        else:
            resultat.append([e])
    return resultat


def resumer(evenements: Sequence[Evenement], minute: int) -> Rapport:
    """
    @param evenements - triés par appareil puis par heure
    @param minute - minute actuelle : une visite récente n'est pas encore un départ
    @returns le rapport
    """
    appareils: defaultdict[Etape, set[str]] = defaultdict(set)
    resultats: defaultdict[Etape, Counter[Resultat]] = defaultdict(Counter)
    for e in evenements:
        appareils[e.etape].add(e.appareil)
        resultats[e.etape][e.resultat] += 1

    toutes = visites(evenements)
    delais: defaultdict[tuple[Etape, Etape], list[int]] = defaultdict(list)
    for visite in toutes:
        for avant, apres in pairwise(visite):
            delais[avant.etape, apres.etape].append(apres.minute - avant.minute)
    terminees = [visite for visite in toutes if minute - visite[-1].minute > PAUSE]

    return Rapport(
        appareils=len({e.appareil for e in evenements}),
        visites=len(toutes),
        en_cours=len(toutes) - len(terminees),
        etapes=sorted(
            (LigneEtape(etape, len(qui), resultats[etape]) for etape, qui in appareils.items()),
            key=lambda ligne: (-ligne.appareils, ligne.etape),
        ),
        departs=Counter(visite[-1].etape for visite in terminees).most_common(),
        passages=sorted(
            (Passage(a, b, len(d), median(d)) for (a, b), d in delais.items()), key=lambda p: (-p.fois, p.depuis, p.vers)
        ),
    )


def en_texte(rapport: Rapport) -> str:
    """@returns le rapport, prêt à lire dans un terminal"""
    lignes = [
        f"{rapport.appareils} appareils, {rapport.visites} visites, dont {rapport.en_cours} en cours",
        "",
        f"{'Étape':<24}{'Appareils':>10}{'Réussi':>9}{'Refusé':>9}{'Panne':>9}",
        *(
            f"{e.etape:<24}{e.appareils:>10}" + "".join(f"{e.resultats[r]:>9}" for r in Resultat)
            for e in rapport.etapes
        ),
        "",
        "Dernière étape avant de partir",
        *(f"{etape:<24}{fois:>10}" for etape, fois in rapport.departs),
        "",
        "D'une étape à l'autre (fois, délai médian en minutes)",
        *(f"{p.depuis} -> {p.vers} : {p.fois}, {p.delai:g} min" for p in rapport.passages),
    ]
    return "\n".join(lignes)


def main() -> None:
    """Efface ce qui est trop vieux, puis affiche le rapport."""
    preparer()
    effacer_anciens()
    print(f"Parcours des {settings.PARCOURS_JOURS} derniers jours, avec l'accord des utilisateurs")
    print(en_texte(resumer(relire(), minute_actuelle())))


if __name__ == "__main__":
    main()
