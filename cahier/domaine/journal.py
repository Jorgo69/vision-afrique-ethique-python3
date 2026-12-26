"""
Journal des écritures : on ajoute, on n'efface jamais (règle M-06).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:12
@ Description: Inscriptions, annulations, corrections et dettes
"""
from dataclasses import dataclass

from cahier.domaine.ligne import Champ, Ligne, Manque, Vente
from cahier.domaine.validation import LigneValidee, PageValidee, Signature

# Les dettes sans nom restent visibles à part, sans être attribuées à quelqu'un
SANS_NOM = Manque.ABSENT


class JournalInvalide(ValueError):
    """L'opération ou l'historique est impossible."""


@dataclass(frozen=True, slots=True)
class Inscription:
    """Ligne entrée dans les comptes. `remplace` : numéro de l'écriture qu'elle corrige."""

    numero: int
    validee: LigneValidee
    remplace: int | None = None


@dataclass(frozen=True, slots=True)
class Annulation:
    """Écriture qui en neutralise une autre, sans la faire disparaître."""

    numero: int
    cible: int
    motif: str
    signature: Signature


type Ecriture = Inscription | Annulation


def cle_client(nom: str) -> str:
    """
    Regroupe les écritures d'un même nom malgré les majuscules et les espaces.

    @param nom - nom écrit dans le cahier
    @returns clé de regroupement ; les orthographes différentes restent séparées (D-025)
    """
    return " ".join(nom.split()).casefold()


def effet_sur_dette(ligne: Ligne) -> int:
    """
    Calcule de combien une ligne change la dette du client.

    @param ligne - vente ou remboursement validé
    @returns le reste dû pour une vente, un nombre négatif pour un remboursement
    @throws JournalInvalide si la somme est inconnue : elle ne doit jamais compter pour zéro
    """
    somme = ligne.reste if isinstance(ligne, Vente) else ligne.montant
    if isinstance(somme, Manque):
        raise JournalInvalide("Une somme inconnue ne peut pas entrer dans une dette")
    return somme.francs if isinstance(ligne, Vente) else -somme.francs


@dataclass(frozen=True, slots=True)
class Journal:
    """
    Suite d'écritures non modifiable. Chaque opération renvoie un nouveau journal.

    L'historique est revérifié à chaque création, y compris s'il vient d'une base de données.
    """

    ecritures: tuple[Ecriture, ...] = ()

    def __post_init__(self) -> None:
        """
        Rejoue l'historique et refuse toute suite impossible.

        @throws JournalInvalide si un numéro saute, ou si une annulation ou une correction est incohérente
        """
        actives: set[int] = set()
        annulees: set[int] = set()
        for rang, ecriture in enumerate(self.ecritures, start=1):
            # Un trou dans les numéros trahit une écriture supprimée (F-03)
            if ecriture.numero != rang:
                raise JournalInvalide(f"Numéro {ecriture.numero} trouvé au rang {rang}")
            if isinstance(ecriture, Inscription):
                # Remplacer sans annuler compterait la même vente deux fois
                if ecriture.remplace is not None:
                    if ecriture.remplace not in annulees:
                        raise JournalInvalide("Seule une écriture annulée et non remplacée peut l'être")
                    # Une seule remplaçante par écriture annulée, pour la même raison
                    annulees.remove(ecriture.remplace)
                actives.add(rang)
                continue
            if not ecriture.motif.strip():
                raise JournalInvalide("Une annulation doit avoir un motif")
            if ecriture.cible not in actives:
                raise JournalInvalide("Seule une ligne active peut être annulée")
            actives.remove(ecriture.cible)
            annulees.add(ecriture.cible)

    def inscrire(self, validee: LigneValidee) -> "Journal":
        """
        Ajoute une ligne validée.

        @param validee - ligne acceptée par une personne (M-08)
        @returns le nouveau journal
        """
        return self._ajouter(Inscription(self._suivant(), validee))

    def inscrire_page(self, page: PageValidee) -> "Journal":
        """
        Ajoute toutes les lignes d'une page, dans l'ordre.

        @param page - page entièrement validée
        @returns le nouveau journal
        """
        debut = self._suivant()
        return self._ajouter(*(Inscription(debut + i, validee) for i, validee in enumerate(page.lignes)))

    def annuler(self, numero: int, motif: str, signature: Signature) -> "Journal":
        """
        Neutralise une ligne, par exemple un doublon.

        @param numero - numéro de la ligne active à annuler
        @param motif - explication obligatoire
        @param signature - qui annule, et quand
        @returns le nouveau journal
        @throws JournalInvalide si la ligne n'est pas active ou si le motif est vide
        """
        return self._ajouter(Annulation(self._suivant(), numero, motif, signature))

    def corriger(self, numero: int, nouvelle: LigneValidee, motif: str, signature: Signature) -> "Journal":
        """
        Remplace une ligne : l'ancienne est annulée, la nouvelle est ajoutée et cite l'ancienne.

        @param numero - numéro de la ligne active à corriger
        @param nouvelle - ligne correcte, elle aussi validée
        @param motif - explication obligatoire
        @param signature - qui corrige, et quand
        @returns le nouveau journal
        @throws JournalInvalide si la ligne n'est pas active ou si le motif est vide
        """
        suivant = self._suivant()
        # Les deux écritures partent ensemble : jamais d'annulation sans son remplacement
        return self._ajouter(
            Annulation(suivant, numero, motif, signature),
            Inscription(suivant + 1, nouvelle, remplace=numero),
        )

    def dettes(self) -> dict[Champ[str], int]:
        """
        Calcule ce que doit chaque client, à partir des seules lignes actives.

        @returns dette en francs par client ; négative si le client a une avance
        """
        annulees = {e.cible for e in self.ecritures if isinstance(e, Annulation)}
        dettes: dict[Champ[str], int] = {}
        for ecriture in self.ecritures:
            if isinstance(ecriture, Annulation) or ecriture.numero in annulees:
                continue
            ligne = ecriture.validee.ligne
            client = cle_client(ligne.client) if isinstance(ligne.client, str) else SANS_NOM
            dettes[client] = dettes.get(client, 0) + effet_sur_dette(ligne)
        return dettes

    def _suivant(self) -> int:
        """@returns le numéro de la prochaine écriture"""
        return len(self.ecritures) + 1

    def _ajouter(self, *nouvelles: Ecriture) -> "Journal":
        """
        @param nouvelles - écritures à ajouter à la fin
        @returns un nouveau journal, l'actuel restant inchangé
        """
        return Journal(self.ecritures + nouvelles)
