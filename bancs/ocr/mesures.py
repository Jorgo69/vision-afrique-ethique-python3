"""
Mesures du banc OCR, sans dépendance : montants exacts et erreurs de caractères.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:33
@ Description: Compare un texte lu à la vérité saisie à la main
"""
import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

# En dessous, c'est plutôt une quantité, un jour ou un mois qu'une somme en francs CFA
MONTANT_MINIMAL = 100

# Groupes de trois chiffres séparés par une espace, un point ou une virgule, sinon nombre simple ou décimal
_NOMBRE = re.compile(r"\d{1,3}(?:[ .,\u00a0\u202f]\d{3})+(?!\d)|\d+(?:,\d{1,2}(?!\d))?")
_SEPARATEURS = re.compile(r"[ .,\u00a0\u202f]")


def nombres(texte: str) -> list[float]:
    """
    Extrait les nombres d'un texte, quelle que soit la façon d'écrire les milliers.

    @param texte - texte écrit ou lu
    @returns les valeurs, dans l'ordre du texte
    """
    valeurs: list[float] = []
    for trouve in _NOMBRE.findall(texte):
        # Une virgule suivie d'un ou deux chiffres est une décimale, suivie de trois un millier
        if re.fullmatch(r"\d+,\d{1,2}", trouve):
            valeurs.append(float(trouve.replace(",", ".")))
        else:
            valeurs.append(int(_SEPARATEURS.sub("", trouve)))
    return valeurs


def distance(a: str, b: str) -> int:
    """
    Compte les caractères à ajouter, retirer ou remplacer pour passer d'un texte à l'autre.

    @param a - premier texte
    @param b - second texte
    @returns distance de Levenshtein
    """
    precedente = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        courante = [i]
        for j, cb in enumerate(b, start=1):
            courante.append(min(precedente[j] + 1, courante[-1] + 1, precedente[j - 1] + (ca != cb)))
        precedente = courante
    return precedente[-1]


@dataclass(frozen=True, slots=True)
class Mesure:
    """Résultat d'une ou plusieurs pages. Les mesures s'additionnent."""

    montants: int = 0
    montants_lus: int = 0
    montants_inventes: int = 0
    caracteres: int = 0
    erreurs: int = 0

    def __add__(self, autre: "Mesure") -> "Mesure":
        """
        @param autre - mesure d'une autre page
        @returns la mesure de l'ensemble
        """
        return Mesure(
            self.montants + autre.montants,
            self.montants_lus + autre.montants_lus,
            self.montants_inventes + autre.montants_inventes,
            self.caracteres + autre.caracteres,
            self.erreurs + autre.erreurs,
        )

    @property
    def taux_montants(self) -> float | None:
        """@returns la part des montants lus exactement, ou None s'il n'y en avait aucun"""
        return self.montants_lus / self.montants if self.montants else None

    @property
    def taux_erreur_caracteres(self) -> float | None:
        """@returns les erreurs rapportées au texte attendu, ou None s'il était vide"""
        return self.erreurs / self.caracteres if self.caracteres else None


def _normaliser(texte: str) -> str:
    """
    @param texte - texte brut
    @returns le texte sans différence de majuscules ni d'espaces
    """
    return " ".join(texte.split()).casefold()


def mesurer(verite: str, lu: str) -> Mesure:
    """
    Compare un texte lu à ce qui est vraiment écrit.

    La position n'est pas vérifiée : un bon montant sur la mauvaise ligne compte comme lu.

    @param verite - texte saisi à la main en regardant la photo
    @param lu - texte rendu par l'OCR
    @returns les comptes de la page
    """
    # Compteurs et non ensembles : deux ventes au même prix sont deux montants
    attendus = Counter(n for n in nombres(verite) if n >= MONTANT_MINIMAL)
    trouves = Counter(n for n in nombres(lu) if n >= MONTANT_MINIMAL)
    a, b = _normaliser(verite), _normaliser(lu)
    return Mesure(
        montants=attendus.total(),
        montants_lus=(attendus & trouves).total(),
        montants_inventes=(trouves - attendus).total(),
        caracteres=len(a),
        erreurs=distance(a, b),
    )


@dataclass(frozen=True, slots=True)
class Mot:
    """Morceau de texte lu, avec sa position en pixels : gauche, milieu vertical et hauteur."""

    texte: str
    gauche: float
    milieu: float
    hauteur: float


def assembler(mots: Iterable[Mot]) -> str:
    """
    Remet les morceaux en lignes, de haut en bas puis de gauche à droite.

    @param mots - morceaux dans un ordre quelconque
    @returns le texte, une ligne par ligne du cahier
    """
    lignes: list[list[Mot]] = []
    for mot in sorted(mots, key=lambda m: m.milieu):
        # Comparer au dernier mot placé suit une ligne qui penche peu à peu
        if lignes and mot.milieu - lignes[-1][-1].milieu < mot.hauteur / 2:
            lignes[-1].append(mot)
        else:
            lignes.append([mot])
    return "\n".join(" ".join(m.texte for m in sorted(ligne, key=lambda m: m.gauche)) for ligne in lignes)
