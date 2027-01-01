"""
Configuration de l'API, lue dans les variables d'environnement ou le fichier .env.

L'API refuse de démarrer si les secrets sont absents, faibles ou publics (E-004).

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 23:34

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 11:15

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 18:54
"""
from base64 import urlsafe_b64decode
from typing import Literal, Self
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, ValidationError, ValidationInfo, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LONGUEUR_MINIMALE = 32
# Une clé au hasard contient environ 30 octets différents sur 32, jamais moins de 16
OCTETS_VARIES = 16
# Débuts des secrets écrits dans le dépôt, qui est public : tout le monde les connaît
DEBUTS_PUBLICS = ("dev_secret_part", "votre_chaine_aleatoire", "une_autre_chaine", "remplace_par")
AIDE = (
    "Créez VISION_SECRET_PART1, VISAGE_CLE et VISAGE_ACCES dans .env (modèle : .env.example), chacun avec :\n"
    '  python3 -c "import secrets; print(secrets.token_urlsafe(32))"'
)


def _lire_cle(texte: str) -> bytes:
    """
    Lit une clé de chiffrement créée par token_urlsafe(32).

    @param texte - 43 caractères
    @returns les 32 octets de la clé
    @throws ValueError si ce n'est pas une vraie clé au hasard, sans la citer
    """
    texte = texte.strip()
    # Une phrase choisie à la main se devine : exiger la forme exacte, et des octets variés
    if len(texte) == 43 and texte.isascii() and texte.replace("-", "").replace("_", "").isalnum():
        cle = urlsafe_b64decode(texte + "=")
        if len(set(cle)) >= OCTETS_VARIES:
            return cle
    raise ValueError("doit être une clé créée par la commande ci-dessous, 43 caractères sans espace")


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
    # Chiffre les empreintes de visage, et rien d'autre. La perdre rend tous les tokens inutilisables
    VISAGE_CLE: str = Field(repr=False)
    # Clés précédentes, séparées par des virgules : elles lisent encore leurs tokens
    VISAGE_CLES_ANCIENNES: str = Field(default="", repr=False)

    # Ouvre les routes du visage. Plusieurs clés séparées par des virgules : une par client, ou pour en changer
    VISAGE_ACCES: str = Field(default="", repr=False)

    # --- Ressemblance à partir de laquelle deux visages sont la même personne (D-046) ---
    # Pas moins de 0,363 : au-dessous, plus d'un inconnu sur 1 000 serait accepté (D-044)
    SEUIL_RESSEMBLANCE: float = Field(default=0.40, ge=0.363, le=0.9)

    # --- Environnement ---
    # Par défaut le plus strict : un oubli ne doit pas désactiver les contrôles
    ENVIRONMENT: Literal["development", "production"] = "production"

    # --- Chargement du modèle au premier appel (True) ou au démarrage (False) ---
    LAZY_LOAD_MODEL: bool = True

    # --- Base des cahiers : un seul fichier, à sauvegarder et à garder hors de git (D-041) ---
    BASE_DONNEES: str = Field(default="donnees/cahiers.db", min_length=1)
    # Décide du jour d'envoi d'une page : une vente du matin ne doit pas paraître écrite le lendemain
    FUSEAU: str = "Africa/Porto-Novo"

    # --- Durée de conservation du parcours, en jours (D-037) ---
    PARCOURS_JOURS: int = Field(default=90, ge=1, le=365)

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
    # Le guidage envoie plusieurs images par seconde : il a ses propres compteurs (D-071)
    GUIDE_PAR_MINUTE: int = Field(default=240, ge=1)
    GUIDE_PAR_MINUTE_ADRESSE: int = Field(default=600, ge=1)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("VISION_SECRET_PART1")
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

    @field_validator("FUSEAU")
    @classmethod
    def _fuseau_connu(cls, fuseau: str) -> str:
        """
        @returns la valeur inchangée
        @throws ValueError si ce fuseau n'existe pas : mieux vaut le savoir au démarrage
        """
        try:
            ZoneInfo(fuseau)
        except (ZoneInfoNotFoundError, ValueError, OSError) as e:
            raise ValueError("doit être un fuseau connu, comme Africa/Porto-Novo") from e
        return fuseau

    @field_validator("VISAGE_CLE", "VISAGE_CLES_ANCIENNES", "VISAGE_ACCES")
    @classmethod
    def _cles_solides(cls, texte: str, info: ValidationInfo) -> str:
        """
        Refuse une clé faible ou mal recopiée, dès le démarrage.

        @param texte - une clé, ou plusieurs anciennes séparées par des virgules
        @returns la valeur inchangée
        @throws ValueError si une clé est inutilisable
        """
        if info.field_name == "VISAGE_CLE" or texte.strip():
            for cle in texte.split(","):
                _lire_cle(cle)
        return texte

    def cles_visage(self) -> list[bytes]:
        """@returns la clé actuelle, qui crée les tokens, puis les anciennes, qui savent encore les lire"""
        anciennes = self.VISAGE_CLES_ANCIENNES.strip()
        return [_lire_cle(cle) for cle in (self.VISAGE_CLE, *(anciennes.split(",") if anciennes else ()))]

    def acces_visage(self) -> list[str]:
        """@returns les clés qui ouvrent les routes du visage. Aucune : routes ouvertes, en développement"""
        return [cle.strip() for cle in self.VISAGE_ACCES.split(",") if cle.strip()]

    @model_validator(mode="after")
    def _secrets_utilisables(self) -> Self:
        """
        Refuse un secret qui sert aussi de clé, et tout secret public en production.

        @returns la configuration inchangée
        @throws ValueError si les secrets ne protègent rien
        """
        if self.VISION_SECRET_PART1.strip() == self.VISAGE_CLE.strip():
            raise ValueError("VISION_SECRET_PART1 et VISAGE_CLE doivent être différents")
        # La clé d'accès est donnée à des clients : elle ne doit rien déchiffrer ni signer
        secrets = {s.strip() for s in (self.VISION_SECRET_PART1, self.VISAGE_CLE, *self.VISAGE_CLES_ANCIENNES.split(","))}
        if secrets.intersection(self.acces_visage()):
            raise ValueError("VISAGE_ACCES doit être différente des autres secrets")
        if self.ENVIRONMENT == "production" and not self.acces_visage():
            raise ValueError("VISAGE_ACCES est obligatoire en production : sans elle, les routes du visage sont ouvertes à tous")
        public = self.VISION_SECRET_PART1.strip().lower().startswith(DEBUTS_PUBLICS)
        if public and self.ENVIRONMENT == "production":
            raise ValueError("VISION_SECRET_PART1 est un exemple publié dans le dépôt, interdit en production")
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
