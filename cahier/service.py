"""
Enchaîne le domaine et la base : valider une page, corriger, annuler, lire les dettes.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:22
@ Description: Chaque fonction travaille dans la transaction de l'appelant

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:46
"""
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from sqlalchemy import Connection

from cahier.domaine.coherence import Constat, controler
from cahier.domaine.doublon import deja_saisie
from cahier.domaine.journal import Annulation, Ecriture, Inscription, Journal, cle_client
from cahier.domaine.ligne import Ligne, NomChamp, Vente
from cahier.domaine.noms import nom_proche
from cahier.domaine.page import ControlePage, RaisonPage, controler_page
from cahier.domaine.suggestion import Suggestion, suggerer
from cahier.domaine.validation import LigneValidee, PageValidee, Signature, ValidationRefusee
from cahier.stockage import pages
from cahier.stockage.journal import ouvrir, prolonger
from cahier.stockage.pages import Brouillon

# Le journal est revérifié en entier à chaque lecture : 20 000 écritures prennent déjà plus d'une seconde
ECRITURES_MAX = 20_000


class CahierPlein(ValueError):
    """Le cahier a trop d'écritures : il faut en commencer un autre."""


class LigneRefusee(ValueError):
    """Une ligne de la page ne peut pas être validée."""

    def __init__(self, rang: int, cause: ValidationRefusee) -> None:
        """
        @param rang - place de la ligne dans la page, à partir de 1
        @param cause - ce que le domaine lui reproche
        """
        super().__init__(str(cause))
        self.rang = rang
        self.cause = cause


@dataclass(frozen=True, slots=True)
class LigneControlee:
    """Ligne, ce qui est à vérifier, et ce que le système propose sans jamais l'appliquer (M-05)."""

    ligne: Ligne
    constats: tuple[Constat, ...]
    suggestions: tuple[Suggestion, ...]


@dataclass(frozen=True, slots=True)
class PageControlee:
    """Ce que le commerçant doit voir avant de valider."""

    brouillon: Brouillon
    lignes: tuple[LigneControlee, ...]
    controle: ControlePage


@dataclass(frozen=True, slots=True)
class Dette:
    """Ce que doit un client. Négatif s'il a une avance."""

    # Dernière façon d'écrire son nom, ou None pour les dettes sans nom
    client: str | None
    francs: int


def controler_brouillon(brouillon: Brouillon, journal: Journal) -> PageControlee:
    """
    @param journal - comptes actuels, pour repérer une page déjà saisie et les noms connus
    @returns la page avec ses constats et ses suggestions
    """
    connues = [e.validee.ligne for e in actives(journal)]
    noms = {ligne.client: None for ligne in connues if isinstance(ligne.client, str)}
    lignes = tuple(
        LigneControlee(ligne, controler(ligne, brouillon.date_envoi), _suggestions(ligne, noms))
        for ligne in brouillon.page.lignes
    )
    return PageControlee(
        brouillon, lignes, controler_page(brouillon.page, deja_saisie(brouillon.page.lignes, connues))
    )


def _suggestions(ligne: Ligne, noms: Iterable[str]) -> tuple[Suggestion, ...]:
    """@returns les sommes calculables, et un client connu si le nom est presque le même"""
    proche = nom_proche(ligne.client, noms) if isinstance(ligne.client, str) else None
    client = (Suggestion(NomChamp.CLIENT, proche),) if proche else ()
    return client + (suggerer(ligne) if isinstance(ligne, Vente) else ())


def _enregistrer(connexion: Connection, cahier_id: str, prolongement: Callable[[Journal], Journal]) -> tuple[Ecriture, ...]:
    """
    Ajoute au journal ce que le domaine calcule.

    @returns les seules écritures ajoutées
    @throws CahierPlein si le cahier dépasserait ECRITURES_MAX
    """
    registre = ouvrir(connexion, cahier_id)
    nouveau = prolongement(registre.journal)
    if len(nouveau.ecritures) > ECRITURES_MAX:
        raise CahierPlein
    prolonger(connexion, registre, nouveau)
    return nouveau.ecritures[len(registre.journal.ecritures) :]


def valider_page(
    connexion: Connection,
    cahier_id: str,
    page_id: str,
    version: int,
    acceptes: Sequence[frozenset[Constat]],
    raisons: frozenset[RaisonPage],
    signature: Signature,
) -> tuple[Ecriture, ...]:
    """
    Fait entrer une page dans les comptes : toutes ses lignes, ou aucune (M-08, M-09).

    @param version - version que le commerçant a sous les yeux
    @param acceptes - constats acceptés, ligne par ligne
    @param raisons - défauts de la page acceptés, dont « déjà saisie »
    @param signature - qui valide, et quand
    @returns les écritures créées
    @throws LigneRefusee avec la place de la première ligne en cause
    @throws ValidationRefusee si le total ou le nombre de lignes ne va pas, ou si la page semble déjà saisie
    @throws PageChangee, PageIntrouvable, PageDejaValidee ou CahierPlein
    """
    brouillon = pages.lire(connexion, cahier_id, page_id)
    pages.verifier_version(brouillon, version)
    if len(acceptes) != len(brouillon.page.lignes):
        raise ValidationRefusee("Il faut une réponse pour chaque ligne")

    lignes = []
    for rang, (ligne, accepte) in enumerate(zip(brouillon.page.lignes, acceptes, strict=True), start=1):
        try:
            lignes.append(LigneValidee(ligne, brouillon.date_envoi, accepte, signature))
        except ValidationRefusee as e:
            raise LigneRefusee(rang, e) from e

    def inscrire(journal: Journal) -> Journal:
        """Compare aux comptes du moment : la même page a pu être validée depuis l'affichage."""
        double = deja_saisie(brouillon.page.lignes, [e.validee.ligne for e in actives(journal)])
        return journal.inscrire_page(PageValidee(brouillon.page, raisons, tuple(lignes), double))

    ajoutees = _enregistrer(connexion, cahier_id, inscrire)
    pages.marquer_validee(connexion, page_id)
    return ajoutees


def corriger(
    connexion: Connection, cahier_id: str, numero: int, nouvelle: LigneValidee, motif: str
) -> tuple[Ecriture, ...]:
    """
    Remplace une écriture. L'ancienne reste visible (M-06).

    @returns l'annulation, puis la nouvelle écriture
    @throws JournalInvalide si l'écriture n'est pas active
    @throws CahierPlein si le cahier est plein
    """
    return _enregistrer(
        connexion, cahier_id, lambda journal: journal.corriger(numero, nouvelle, motif, nouvelle.signature)
    )


def annuler(
    connexion: Connection, cahier_id: str, numero: int, motif: str, signature: Signature
) -> tuple[Ecriture, ...]:
    """
    Neutralise une écriture, par exemple une vente comptée deux fois.

    @returns l'annulation
    @throws JournalInvalide si l'écriture n'est pas active
    @throws CahierPlein si le cahier est plein
    """
    return _enregistrer(connexion, cahier_id, lambda journal: journal.annuler(numero, motif, signature))


def annulations(journal: Journal) -> dict[int, int]:
    """@returns pour chaque écriture annulée, le numéro de celle qui l'annule"""
    return {e.cible: e.numero for e in journal.ecritures if isinstance(e, Annulation)}


def actives(journal: Journal) -> list[Inscription]:
    """@returns les écritures qui comptent, dans l'ordre"""
    annulees = annulations(journal)
    return [e for e in journal.ecritures if isinstance(e, Inscription) and e.numero not in annulees]


def dettes(journal: Journal) -> list[Dette]:
    """@returns les clients qui doivent quelque chose ou ont une avance, la plus grosse dette d'abord"""
    noms = {
        cle_client(e.validee.ligne.client): e.validee.ligne.client
        for e in actives(journal)
        if isinstance(e.validee.ligne.client, str)
    }
    liste = [
        Dette(noms[client] if isinstance(client, str) else None, francs)
        for client, francs in journal.dettes().items()
        if francs != 0
    ]
    return sorted(liste, key=lambda dette: (-dette.francs, dette.client or ""))
