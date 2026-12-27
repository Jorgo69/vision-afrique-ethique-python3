"""
Entrées et sorties des routes du cahier.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:19
@ Description: Formes strictes : un champ inconnu est refusé

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 11:04
"""
from pydantic import BaseModel, ConfigDict, Field


class Entree(BaseModel):
    """Base des demandes : un champ mal écrit est refusé, au lieu d'être ignoré en silence."""

    model_config = ConfigDict(extra="forbid")


class CahierCree(BaseModel):
    """Réponse de POST /cahiers. Montrée une seule fois."""

    id: str = Field(description="Identifiant du cahier, à mettre dans l'adresse des demandes")
    cle: str = Field(description="Clé d'accès, à garder dans l'application")
    code_secours: str = Field(
        description="Code de secours, à noter sur papier. Sert si le téléphone est perdu",
        examples=["7K2QF-9MWXA-04TBN-HD6PR"],
    )


class NouvelleCle(BaseModel):
    """Nouvelle clé d'accès. L'ancienne ne marche plus."""

    cle: str


class CahierRetrouve(NouvelleCle):
    """Réponse de POST /cahiers/recuperation."""

    id: str = Field(description="Identifiant du cahier, à mettre dans l'adresse des demandes")


class NouveauSecours(BaseModel):
    """Nouveau code de secours. L'ancien ne marche plus."""

    code_secours: str


class Recuperation(Entree):
    """Demande de POST /cahiers/{id}/recuperation."""

    code_secours: str = Field(max_length=64, description="Code noté à la création")
