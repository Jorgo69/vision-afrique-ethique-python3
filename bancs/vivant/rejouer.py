"""
Rejoue les essais gardés avec le code de l'API, et donne les taux d'erreur.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:05
@ Description: python -m bancs.vivant.rejouer [--effacer p01]

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 21:34
"""
import argparse
import logging
from collections.abc import Iterable
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from bancs.vivant.captures import DOSSIER, Essai, effacer, relire
from bancs.vivant.mesures import ACCEPTE, Resultat, rapport
from services.controle_image import ImageRefusee, controler_image
from services.preuve_de_vie import correspond, verifier_photos

type Reference = NDArray[np.float32]


def juger(essai: Essai, reference: Reference | None) -> tuple[str, Reference | None]:
    """
    Donne la réponse de l'API à un essai, défi supposé valable.

    @param essai - photos et mouvements
    @param reference - empreinte de la personne déjà enregistrée, ou None pour un enregistrement
    @returns la réponse, et l'empreinte à enregistrer si l'essai est accepté
    """
    try:
        for numero, photo in enumerate(essai.photos, start=1):
            try:
                controler_image(photo)
            except ImageRefusee as e:
                raise ImageRefusee(e.code, numero) from e
        empreintes = verifier_photos(essai.photos, essai.ordres)
    except ImageRefusee as e:
        return e.code.value, None
    if reference is not None and not correspond(empreintes, reference, essai.ordres):
        return "AUTRE_PERSONNE", None
    return ACCEPTE, empreintes[0]


def rejouer(essais: Iterable[Essai]) -> list[Resultat]:
    """
    Juge tous les essais.

    Le premier essai réussi d'une personne l'enregistre ; les suivants sont comparés à lui. Une attaque
    est comparée à la personne imitée si elle est enregistrée, sinon elle tente de l'enregistrer.
    """
    references: dict[str, Reference] = {}
    resultats = []
    # Les vraies personnes d'abord : une attaque ne doit pas servir de référence
    for essai in sorted(essais, key=lambda e: e.type != "vraie"):
        reponse, empreinte = juger(essai, references.get(essai.personne))
        if empreinte is not None and essai.type == "vraie":
            references.setdefault(essai.personne, empreinte)
        resultats.append(Resultat(essai.type, reponse))
    return resultats


def main() -> None:
    """Affiche les taux, ou efface les captures d'une personne qui le demande."""
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("--dossier", type=Path, default=DOSSIER)
    options.add_argument("--effacer", metavar="CODE", help="effacer toutes les captures d'une personne, par exemple p01")
    choix = options.parse_args()
    if choix.effacer:
        print(f"{effacer(choix.effacer, choix.dossier)} essais effacés pour {choix.effacer}")
        return
    # Une ligne de journal par photo noierait le résultat
    logging.disable(logging.INFO)
    print("\n".join(rapport(rejouer(relire(choix.dossier)))))


if __name__ == "__main__":
    main()
