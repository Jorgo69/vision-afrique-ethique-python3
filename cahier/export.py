"""
Exporte les lignes actives en CSV, lisible par un tableur et sans formule piégée (F-05).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:22
@ Description: Séparateur, accents et virgules prévus pour un tableur français
"""
import csv
import io
import unicodedata

from cahier.domaine.journal import Journal
from cahier.domaine.ligne import Champ, Manque, Remboursement
from cahier.domaine.montant import Montant
from cahier.domaine.quantite import MILLIEMES_PAR_UNITE, Quantite
from cahier.service import actives

COLONNES = (
    "Numéro", "Type", "Date", "Client", "Article", "Quantité", "Prix", "Total", "Payé", "Reste", "Remboursé", "Envoyé le",
)
# Un tableur exécute une cellule qui commence ainsi, même venue d'un fichier texte
_DEBUTS_DE_FORMULE = "=+-@"


def neutraliser(texte: str) -> str:
    """
    Rend un texte inoffensif dans un tableur.

    @param texte - texte écrit dans le cahier, donc quelconque
    @returns le texte sur une ligne, précédé d'une apostrophe s'il ressemble à une formule
    """
    # Retours à la ligne et caractères invisibles : ils peuvent cacher ou couper une cellule
    propre = " ".join("".join(c if c.isprintable() else " " for c in texte).split())
    # NFKC ramène les signes pleine largeur, comme « ＝ », à leur forme simple : certains tableurs le font aussi
    if unicodedata.normalize("NFKC", propre)[:1] in tuple(_DEBUTS_DE_FORMULE):
        return f"'{propre}"
    return propre


def quantite_decimale(quantite: Quantite, virgule: str) -> str:
    """@returns la quantité sans zéro inutile, comme « 2,5 » ou « 3 »"""
    unites, milliemes = divmod(quantite.milliemes, MILLIEMES_PAR_UNITE)
    return f"{unites}{virgule}{milliemes:03d}".rstrip("0") if milliemes else str(unites)


def _cellule(valeur: Champ[object]) -> str:
    """@returns une cellule vide si rien n'est écrit, « illisible » si ce qui est écrit n'a pas pu être lu"""
    match valeur:
        case Manque():
            return "" if valeur is Manque.ABSENT else valeur.value
        case Montant():
            return str(valeur.francs)
        case Quantite():
            return quantite_decimale(valeur, ",")
        case str():
            return neutraliser(valeur)
        case _:
            return str(valeur)


def en_csv(journal: Journal) -> str:
    """
    Écrit les lignes actives. Les lignes annulées ou remplacées n'y sont pas.

    @param journal - journal vérifié
    @returns le contenu du fichier
    """
    sortie = io.StringIO()
    # Marque attendue par Excel : sans elle, les accents sont abîmés
    sortie.write("\ufeff")
    # Point-virgule : un tableur français prend la virgule pour des décimales
    tableau = csv.writer(sortie, delimiter=";", lineterminator="\r\n")
    tableau.writerow(COLONNES)
    for ecriture in actives(journal):
        ligne = ecriture.validee.ligne
        milieu: tuple[Champ[object], ...]
        if isinstance(ligne, Remboursement):
            type_, milieu = "remboursement", (Manque.ABSENT,) * 6 + (ligne.montant,)
        else:
            type_ = "vente"
            milieu = (
                ligne.article, ligne.quantite, ligne.prix, ligne.total, ligne.paye, ligne.reste, Manque.ABSENT,
            )
        tableau.writerow(
            [
                str(ecriture.numero),
                type_,
                *map(_cellule, (ligne.date, ligne.client, *milieu)),
                ecriture.validee.date_envoi.isoformat(),
            ]
        )
    return sortie.getvalue()
