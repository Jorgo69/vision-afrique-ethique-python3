"""
Configuration de l'API, lue dans les variables d'environnement ou le fichier .env.

L'API refuse de démarrer si les secrets sont absents, faibles ou publics (E-004).

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 23:34

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 08:58
"""
from typing import Literal, Self

from pydantic import Field, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LONGUEUR_MINIMALE = 32
# Débuts des secrets écrits dans le dépôt, qui est public : tout le monde les connaît
DEBUTS_PUBLICS = ("dev_secret_part", "votre_chaine_aleatoire", "une_autre_chaine", "remplace_par")
AIDE = (
    "Créez deux secrets différents dans .env (modèle : .env.example), chacun avec :\n"
    '  python3 -c "import secrets; print(secrets.token_urlsafe(32))"'
)


class ConfigurationRefusee(RuntimeError):
    """La configuration ne permet pas un démarrage sûr. Le message ne contient aucun secret."""


class Settings(BaseSettings):
    """
    Variables d'environnement validées.

    Les modèles de visage ne sont chargés qu'au premier appel si LAZY_LOAD_MODEL
    vaut True. Leurs fichiers sont vérifiés au démarrage dans tous les cas.
    """

    # --- Secrets : aucune valeur par défaut, et jamais affichés (repr=False) ---
    VISION_SECRET_PART1: str = Field(repr=False)
    VISION_SECRET_PART2: str = Field(repr=False)

    # --- Environnement ---
    # Par défaut le plus strict : un oubli ne doit pas désactiver les contrôles
    ENVIRONMENT: Literal["development", "production"] = "production"

    # --- Chargement du modèle au premier appel (True) ou au démarrage (False) ---
    LAZY_LOAD_MODEL: bool = True

    # --- Analyses d'image menées en même temps ; les suivantes attendent (E-005) ---
    ANALYSES_SIMULTANEES: int = Field(default=1, ge=1, le=8)

    # --- Envois massifs (F-08) : au-delà, 503 pour la file et 429 pour le débit ---
    # Chaque demande en attente garde son image en mémoire, 10 Mo au plus
    ANALYSES_EN_ATTENTE: int = Field(default=20, ge=0, le=200)
    # « Appelant » : un appareil, ou une adresse pour les demandes sans numéro d'appareil (D-037)
    DEBIT_PAR_MINUTE: int = Field(default=30, ge=1)
    PLACES_PAR_APPELANT: int = Field(default=3, ge=1)
    # Filet pour une adresse entière, tous appareils compris
    DEBIT_PAR_MINUTE_ADRESSE: int = Field(default=300, ge=1)
    PLACES_PAR_ADRESSE: int = Field(default=15, ge=1)
    APPAREILS_PAR_HEURE: int = Field(default=20, ge=1)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("VISION_SECRET_PART1", "VISION_SECRET_PART2")
    @classmethod
    def _secret_assez_long(cls, secret: str) -> str:
        """
        Refuse un secret court, vide ou fait d'espaces.

        @param secret - valeur reçue
        @returns la valeur inchangée
        @throws ValueError si elle est trop faible
        """
        if len(secret.strip()) < LONGUEUR_MINIMALE:
            raise ValueError(f"doit contenir au moins {LONGUEUR_MINIMALE} caractères")
        return secret

    @model_validator(mode="after")
    def _secrets_utilisables(self) -> Self:
        """
        Refuse deux secrets identiques, et tout secret public en production.

        @returns la configuration inchangée
        @throws ValueError si les secrets ne protègent rien
        """
        secrets = (self.VISION_SECRET_PART1, self.VISION_SECRET_PART2)
        if secrets[0] == secrets[1]:
            raise ValueError("les deux secrets doivent être différents")
        publics = any(secret.strip().lower().startswith(DEBUTS_PUBLICS) for secret in secrets)
        if publics and self.ENVIRONMENT == "production":
            raise ValueError("un des secrets est un exemple publié dans le dépôt, interdit en production")
        return self


def charger_settings(env_file: str | None = ".env") -> Settings:
    """
    Lit et valide la configuration.

    @param env_file - fichier à lire, ou None pour les seules variables d'environnement
    @returns la configuration validée
    @throws ConfigurationRefusee avec les problèmes et la marche à suivre, sans aucune valeur reçue
    """
    try:
        return Settings(_env_file=env_file)
    except ValidationError as erreur:
        # Garder seulement le nom et la raison : pydantic affiche sinon la valeur, donc le secret
        problemes = [
            f"- {'.'.join(map(str, detail['loc'])) or 'secrets'} : {detail['msg'].removeprefix('Value error, ')}"
            for detail in erreur.errors(include_url=False, include_input=False, include_context=False)
        ]
    raise ConfigurationRefusee("\n".join(["Démarrage refusé, configuration non sûre :", *problemes, AIDE]))


# Instance importée dans toute l'application : une configuration refusée arrête le démarrage ici
settings = charger_settings()
