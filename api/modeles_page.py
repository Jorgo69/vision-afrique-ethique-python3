"""
Entrées et sorties des routes de pages, d'écritures et de dettes.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:24
@ Description: Montants entiers, quantités en texte décimal, champs illisibles nommés

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:52
"""
import datetime as dt
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, Field, StrictInt, StringConstraints, model_validator

from api.modeles_cahier import Entree
from cahier.domaine.coherence import Raison
from cahier.domaine.ligne import NomChamp
from cahier.domaine.montant import PLAFOND
from cahier.domaine.page import RaisonPage
from cahier.lecture.photo import Conseil

LIGNES_MAX = 100


def _date_ecrite(valeur: object) -> object:
    """Refuse un nombre, que pydantic lirait comme des secondes depuis 1970."""
    if valeur is None or isinstance(valeur, dt.date) or (isinstance(valeur, str) and len(valeur) == 10):
        return valeur
    raise ValueError("date attendue sous la forme 2026-12-27")


type Texte = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
type Francs = Annotated[StrictInt, Field(ge=0, le=PLAFOND, description="Francs CFA, sans virgule")]
type Jour = Annotated[dt.date, BeforeValidator(_date_ecrite)]
type Quantites = Annotated[
    str, StringConstraints(pattern=r"^[0-9]{1,7}([.,][0-9]{1,3})?$"), Field(examples=["3", "2.5"])
]
type Motif = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class _Ligne(Entree):
    """
    Champs communs. `null` ou absent : rien n'est écrit dans le cahier.

    Un champ écrit mais impossible à lire vaut `null` et son nom est dans `illisibles`.
    """

    date: Jour | None = None
    client: Texte | None = None
    illisibles: list[NomChamp] = Field(default_factory=list, max_length=8)
    a_confirmer: list[NomChamp] = Field(
        default_factory=list,
        max_length=8,
        description="Valeurs lues sur la photo. À renvoyer tel quel, sauf les champs que le commerçant a retapés",
    )

    @model_validator(mode="after")
    def _illisibles_vides(self) -> "_Ligne":
        """@throws ValueError si un champ cité contredit sa valeur, ou n'existe pas dans cette ligne"""
        for champ in self.illisibles:
            if getattr(self, champ.value, "") is not None:
                raise ValueError(f"« {champ.value} » ne peut pas être illisible ici")
        for champ in self.a_confirmer:
            if getattr(self, champ.value, None) is None:
                raise ValueError(f"« {champ.value} » n'a pas de valeur à confirmer")
        return self


class VenteModele(_Ligne):
    """Vente, comme « 2 sacs de riz à 15 000, payé 20 000, reste 10 000 »."""

    type: Literal["vente"]
    article: Texte | None = None
    quantite: Quantites | None = None
    prix: Francs | None = None
    total: Francs | None = None
    paye: Francs | None = None
    reste: Francs | None = None


class RemboursementModele(_Ligne):
    """Paiement d'une ancienne dette, comme « Awa a payé 5 000 »."""

    type: Literal["remboursement"]
    montant: Francs | None = None


type LigneModele = Annotated[VenteModele | RemboursementModele, Field(discriminator="type")]


class PageSaisie(Entree):
    """Page du cahier, telle qu'elle est écrite."""

    lignes: list[LigneModele] = Field(min_length=1, max_length=LIGNES_MAX)
    total: Francs | None = Field(default=None, description="Total écrit en bas de page, s'il existe")
    total_illisible: bool = False

    @model_validator(mode="after")
    def _total_coherent(self) -> "PageSaisie":
        """@throws ValueError si le total est à la fois lu et illisible"""
        if self.total_illisible and self.total is not None:
            raise ValueError("un total illisible n'a pas de valeur")
        return self


class PageModifiee(PageSaisie):
    """Nouvelle version d'une page en attente."""

    version: StrictInt = Field(description="Version que le commerçant avait sous les yeux")


class ConstatModele(Entree):
    """Ce qui est à vérifier, et le champ à regarder en premier."""

    raison: Raison
    champ: NomChamp


class ConstatMontre(ConstatModele):
    """Constat affiché au commerçant."""

    a_corriger: bool = Field(description="True : une valeur est à saisir. False : il peut accepter tel quel")


class SuggestionModele(BaseModel):
    """Valeur calculée, à proposer. Elle n'est jamais appliquée toute seule."""

    champ: NomChamp
    valeur: int | str


class LigneMontree(BaseModel):
    """Ligne, défauts et propositions."""

    ligne: LigneModele
    constats: list[ConstatMontre]
    suggestions: list[SuggestionModele]


class PageMontree(BaseModel):
    """Page en attente de validation. Rien n'est encore dans les comptes."""

    id: str
    version: int
    date_envoi: dt.date
    lignes: list[LigneMontree]
    total: int | None
    total_illisible: bool
    somme: int | None = Field(description="Somme des ventes, ou null si un total manque")
    raisons_page: list[RaisonPage]
    lu: list[str] = Field(description="Texte lu sur la photo, à montrer à côté. Vide pour une saisie à la main")


class PageLue(PageMontree):
    """Page lue sur une photo. Chaque somme attend l'accord du commerçant."""

    conseils: list[Conseil] = Field(description="Ce qui a pu gêner la lecture. Vide si tout va bien")


class PagesMontrees(BaseModel):
    """Pages en attente."""

    pages: list[PageMontree]


class Validation(Entree):
    """Accord du commerçant, sur ce qu'il a sous les yeux."""

    version: StrictInt
    acceptes: list[Annotated[list[ConstatModele], Field(max_length=20)]] = Field(
        max_length=LIGNES_MAX, description="Constats acceptés, une liste par ligne, vide si la ligne est juste"
    )
    raisons_page: list[RaisonPage] = Field(default_factory=list, max_length=5)


class Correction(Entree):
    """Remplacement d'une ligne déjà dans les comptes."""

    ligne: LigneModele
    acceptes: list[ConstatModele] = Field(default_factory=list, max_length=20)
    motif: Motif


class AnnulationDemandee(Entree):
    """Annulation d'une ligne déjà dans les comptes."""

    motif: Motif


class SignatureModele(BaseModel):
    """Qui a décidé, et quand, à l'heure du serveur."""

    auteur: str
    moment: dt.datetime


class InscriptionModele(BaseModel):
    """Ligne entrée dans les comptes."""

    type: Literal["inscription"] = "inscription"
    numero: int
    ligne: LigneModele
    date_envoi: dt.date
    acceptes: list[ConstatModele]
    signature: SignatureModele
    remplace: int | None = Field(description="Écriture que celle-ci corrige")
    annulee_par: int | None = Field(description="Écriture qui l'annule. null : elle compte")


class AnnulationModele(BaseModel):
    """Écriture qui en neutralise une autre."""

    type: Literal["annulation"] = "annulation"
    numero: int
    cible: int
    motif: str
    signature: SignatureModele


type EcritureModele = Annotated[InscriptionModele | AnnulationModele, Field(discriminator="type")]


class EcrituresMontrees(BaseModel):
    """Morceau du journal."""

    ecritures: list[EcritureModele]
    suivant: int | None = Field(description="À passer dans « apres » pour la suite. null : c'est la fin")


class DetteModele(BaseModel):
    """Ce que doit un client. Négatif s'il a une avance."""

    client: str | None = Field(description="null : dettes sans nom de client")
    montant: int


class DettesMontrees(BaseModel):
    """Dettes, la plus grosse d'abord."""

    dettes: list[DetteModele]
    total: int = Field(description="Ce que tous doivent, avances déduites")
