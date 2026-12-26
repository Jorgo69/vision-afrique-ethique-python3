"""
Quantités exactes en millièmes, et leur produit par un prix (règle M-10).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 14:01
@ Description: Type Quantite et calcul prix_total sans arrondi
"""
from dataclasses import dataclass
from enum import Enum

from cahier.domaine.montant import PLAFOND, Montant

# 1 unité = 1000 millièmes : 2,5 kg s'écrit 2500, sans nombre à virgule (D-016)
MILLIEMES_PAR_UNITE = 1000
# Un million d'unités sur une seule ligne : au-delà, c'est une lecture aberrante
PLAFOND_MILLIEMES = 1_000_000 * MILLIEMES_PAR_UNITE


class QuantiteInvalide(ValueError):
    """La valeur ne peut pas être une quantité vendue."""


@dataclass(frozen=True, slots=True, order=True)
class Quantite:
    """Quantité vendue, strictement positive, exacte au millième et non modifiable."""

    milliemes: int

    def __post_init__(self) -> None:
        """
        Contrôle la valeur dès la création.

        @throws QuantiteInvalide si la valeur n'est pas un entier entre 1 et PLAFOND_MILLIEMES
        """
        # Même piège que pour Montant : True serait accepté comme 1
        if type(self.milliemes) is not int:
            raise QuantiteInvalide("Une quantité doit être un nombre entier de millièmes")
        if not 1 <= self.milliemes <= PLAFOND_MILLIEMES:
            raise QuantiteInvalide(f"Une quantité doit être comprise entre 1 et {PLAFOND_MILLIEMES} millièmes")

    @classmethod
    def unites(cls, nombre: int) -> "Quantite":
        """
        Crée une quantité entière, comme 3 sacs.

        @param nombre - nombre entier d'unités
        @returns la quantité correspondante
        @throws QuantiteInvalide si le nombre n'est pas un entier valide
        """
        # Contrôle avant la multiplication : True * 1000 deviendrait un entier acceptable
        if type(nombre) is not int:
            raise QuantiteInvalide("Un nombre d'unités doit être entier, sinon utiliser les millièmes")
        return cls(nombre * MILLIEMES_PAR_UNITE)


class RaisonProduit(Enum):
    """Pourquoi un produit ne donne pas un montant."""

    NON_ENTIER = "non_entier"
    HORS_PLAFOND = "hors_plafond"


@dataclass(frozen=True, slots=True)
class ProduitImpossible:
    """Produit qui n'est pas un montant valide, avec sa valeur exacte à montrer au commerçant."""

    raison: RaisonProduit
    milliemes_de_franc: int


def prix_total(quantite: Quantite, prix: Montant) -> Montant | ProduitImpossible:
    """
    Multiplie une quantité par un prix unitaire, sans jamais arrondir.

    @param quantite - quantité vendue
    @param prix - prix d'une unité
    @returns le montant exact, ou la raison pour laquelle il n'existe pas

    post: implies(isinstance(__return__, Montant), __return__.francs * 1000 == quantite.milliemes * prix.francs)
    post: implies(not isinstance(__return__, Montant), __return__.milliemes_de_franc == quantite.milliemes * prix.francs)
    """
    # Le produit est en millièmes de franc : il reste entier, donc exact
    produit = quantite.milliemes * prix.francs

    # Contrôler le plafond d'abord : un produit démesuré est plus grave qu'une décimale
    if produit > PLAFOND * MILLIEMES_PAR_UNITE:
        return ProduitImpossible(RaisonProduit.HORS_PLAFOND, produit)

    francs, reste = divmod(produit, MILLIEMES_PAR_UNITE)
    # Un reste signifie des fractions de franc : au commerçant de trancher (M-10)
    if reste != 0:
        return ProduitImpossible(RaisonProduit.NON_ENTIER, produit)
    return Montant(francs)
