"""
Schémas Pydantic pour la validation et documentation des données.

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 23:28

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 09:58

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 20:50
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# --- SCHÉMAS DE RÉPONSE ---

class DeviceResponse(BaseModel):
    """
    Réponse de l'endpoint /appareils
    """
    device_id: str = Field(
        ...,
        description="Numéro signé, à renvoyer dans l'en-tête X-Device-ID à chaque appel"
    )


class TokenizeResponse(BaseModel):
    """
    Réponse de l'endpoint /face/tokenize
    """
    status: str = Field(
        default="success",
        description="Statut de la requête"
    )
    token: str = Field(
        ...,
        description="Empreinte du visage, chiffrée. Donnée biométrique : à garder avec l'accord de la personne",
        examples=["v1.sface-2021dec.3f9a1c07.Qm9uam91ciBsZXMgY3VyaWV1eA..."],
        min_length=50
    )

    model_config = ConfigDict(
        json_schema_extra={
        "example": {
            "status": "success",
            "token": "v1.sface-2021dec.3f9a1c07.Qm9uam91ciBsZXMgY3VyaWV1eA..."
        }
    }
    )


class ChallengeResponse(BaseModel):
    """
    Réponse de l'endpoint /face/defis
    """
    challenge: str = Field(
        ...,
        description="Défi signé, à renvoyer tel quel avec les photos. Sert une seule fois"
    )
    moves: list[Literal["face", "gauche", "droite"]] = Field(
        ...,
        description="Sens de la tête pour chaque photo, dans l'ordre. Gauche et droite de la personne",
        examples=[["face", "droite", "gauche", "face"]]
    )
    expires_in: int = Field(
        ...,
        description="Secondes pour envoyer les photos"
    )


class GuideResponse(BaseModel):
    """
    Réponse de l'endpoint /face/guide
    """
    problem: Literal["absent", "plusieurs", "loin", "flou"] | None = Field(
        ...,
        description="Ce qui empêche de se servir de l'image, ou null si elle est bonne"
    )
    direction: Literal["face", "gauche", "droite"] | None = Field(
        ...,
        description="Sens de la tête, ou null entre deux. Gauche et droite de la personne"
    )
    turn: float = Field(
        ...,
        description="Part du mouvement faite : 1 vers la gauche ou -1 vers la droite quand la tête est assez tournée",
        examples=[0.6]
    )
    sharpness: float = Field(
        ...,
        description="Netteté du visage : 1 à la limite acceptée, 0 sans visage. Une photo plus nette est mieux reconnue",
        examples=[2.4]
    )


class MatchResponse(BaseModel):
    """
    Réponse de l'endpoint /face/match
    """
    status: str = Field(
        default="success",
        description="Statut de la requête"
    )
    match_found: bool = Field(
        ...,
        description="True si les deux visages se ressemblent assez, False sinon"
    )
    detail: str = Field(
        ...,
        description="Message explicatif du résultat"
    )

    model_config = ConfigDict(
        json_schema_extra={
        "examples": [
            {
                "summary": "Correspondance trouvée",
                "value": {
                    "status": "success",
                    "match_found": True,
                    "detail": "Correspondance trouvée : les deux visages se ressemblent assez."
                }
            },
            {
                "summary": "Pas de correspondance",
                "value": {
                    "status": "success",
                    "match_found": False,
                    "detail": "Le visage ne correspond pas au token de référence."
                }
            }
        ]
    }
    )
