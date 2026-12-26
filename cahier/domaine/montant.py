"""
Montants en francs CFA : entiers, exacts, jamais négatifs (règle M-01).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 14:01
@ Description: Type Montant et ses calculs
"""
from dataclasses import dataclass

# Limite technique : bien au-delà d'un cahier de commerce, elle attrape une lecture aberrante
PLAFOND = 999_999_999_999


class MontantInvalide(ValueError):
    """La valeur ne peut pas être un montant en francs CFA."""


@dataclass(frozen=True, slots=True, order=True)
class Montant:
    """
    Somme en francs CFA, non modifiable.

    Un montant qui existe est forcément valide : le contrôle est fait à la création.
    """

    francs: int

    def __post_init__(self) -> None:
        """
        Contrôle la valeur dès la création.

        @throws MontantInvalide si la valeur n'est pas un entier entre 0 et PLAFOND
        """
        # bool est un int pour Python : True deviendrait 1 F sans ce contrôle strict
        if type(self.francs) is not int:
            raise MontantInvalide("Un montant doit être un nombre entier de francs")
        if not 0 <= self.francs <= PLAFOND:
            raise MontantInvalide(f"Un montant doit être compris entre 0 et {PLAFOND}")

    def __add__(self, autre: "Montant") -> "Montant":
        """
        Additionne deux montants.

        @param autre - montant à ajouter
        @returns la somme exacte
        @throws MontantInvalide si la somme dépasse le plafond
        """
        return Montant(self.francs + autre.francs)

    def ecart(self, autre: "Montant") -> int:
        """
        Mesure la différence avec un autre montant.

        @param autre - montant de comparaison
        @returns différence signée en francs : un int, car un Montant n'est jamais négatif

        post: (__return__ == 0) == (self.francs == autre.francs)
        post: autre.francs + __return__ == self.francs
        """
        return self.francs - autre.francs
