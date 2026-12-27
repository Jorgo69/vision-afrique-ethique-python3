"""
Point d'entrée de l'API : cycle de vie, documentation OpenAPI et routes de santé.

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 23:28

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 11:04
"""
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from limits import RateLimitItemPerHour, RateLimitItemPerMinute

# Import du routeur et du texte de présentation
from api.application import ADRESSE, PageDuCahier, est_la_page
from api.description import DESCRIPTION
from api.endpoints import appareil, cahiers, face, pages, parcours, photos, vivant
from api.erreurs_cahier import brancher
from api.erreurs_saisie import saisie_refusee
from cahier.lecture.moteur import verifier_modeles
from cahier.stockage.base import preparer

# Import de la configuration et du logger
from core.config import settings
from core.logger import setup_logger
from parcours.observateur import Observateur
from services.appareil import ControleAppareil, cle_appelant, cle_creation
from services.debit import Debit, LimiteDebit, cle_adresse
from services.face_extractor import preload_model
from services.suivi import Suivi
from services.taille_requete import LimiteTaille

logger = setup_logger(__name__)

# --- GESTION DU LIFECYCLE ---

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """
    Gère le cycle de vie de l'application.

    Startup:
    - Vérifie les fichiers des modèles, et refuse de démarrer s'ils sont absents ou modifiés
    - Les charge tout de suite si LAZY_LOAD_MODEL=False, sinon au premier appel

    Shutdown:
    - Nettoie les ressources
    """
    # =============== STARTUP ===============
    logger.info("🚀 Démarrage de l'application FaceAuth API...")
    logger.info(f"Environnement: {settings.ENVIRONMENT}")
    logger.info(f"Lazy loading: {settings.LAZY_LOAD_MODEL}")

    # Un modèle absent ou modifié arrête le démarrage, avec la marche à suivre
    preload_model()
    verifier_modeles()
    # Tables créées ou mises à jour. Une base illisible arrête aussi le démarrage
    preparer()
    logger.info("✅ Application démarrée avec succès !")

    yield  # L'application tourne ici

    # =============== SHUTDOWN ===============
    logger.info("🛑 Arrêt : Nettoyage des ressources...")
    logger.info("✅ Application arrêtée proprement")


# --- PERSONNALISATION OPENAPI ---

class FaceAuthAPI(FastAPI):
    """Application FastAPI dont la documentation inclut le schéma d'erreur standard."""

    def openapi(self) -> dict[str, Any]:
        """
        Construit la documentation OpenAPI/Swagger, une seule fois.

        @returns schéma OpenAPI enrichi du modèle ErrorResponse
        """
        if self.openapi_schema:
            return self.openapi_schema

        openapi_schema = get_openapi(
            title="🌍 FaceAuth API",
            version="1.0.0",
            description=self.description,
            routes=self.routes,
            contact=self.contact,
            license_info=self.license_info
        )

        # Ajouter le schéma d'erreur standard
        openapi_schema["components"]["schemas"]["ErrorResponse"] = {
            "type": "object",
            "properties": {
                "detail": {
                    "type": "object",
                    "properties": {
                        "error": {
                            "type": "object",
                            "properties": {
                                "code": {
                                    "type": "string",
                                    "example": "NO_FACE_DETECTED",
                                    "description": "Code d'erreur unique"
                                },
                                "message": {
                                    "type": "string",
                                    "example": "Aucun visage détecté dans l'image",
                                    "description": "Message principal"
                                },
                                "details": {
                                    "type": "string",
                                    "example": "Assurez-vous que le visage est visible...",
                                    "description": "Détails et recommandations"
                                },
                                "photo": {
                                    "type": "integer",
                                    "example": 2,
                                    "description": "Numéro de la photo en cause, avec une preuve de vie seulement"
                                }
                            },
                            "required": ["code", "message"]
                        }
                    },
                    "required": ["error"]
                }
            }
        }

        self.openapi_schema = openapi_schema
        return self.openapi_schema


# --- INITIALISATION DE L'APPLICATION ---

app = FaceAuthAPI(
    title="🌍 FaceAuth API",
    description=DESCRIPTION,
    version="1.0.0",
    lifespan=lifespan,
    contact={
        "name": "FaceAuth Support",
        "url": "https://github.com/Jorgo69/vision-afrique-ethique-python3"
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT"
    },
    openapi_tags=[
        {
            "name": "Santé",
            "description": "Endpoints de vérification du statut de l'API"
        },
        {
            "name": "Appareils",
            "description": "Numéro qui distingue deux appareils derrière la même adresse"
        },
        {
            "name": "Visage",
            "description": "Création d'un token à partir d'une photo, et vérification"
        },
        {
            "name": "Preuve de vie",
            "description": "Les mêmes services, avec quatre photos qui suivent des mouvements tirés au hasard"
        },
        {
            "name": "Cahier",
            "description": "Cahier de ventes et de dettes, protégé par une clé"
        },
        {
            "name": "Parcours",
            "description": "Écrans ouverts, gardés 90 jours et seulement avec l'accord de l'utilisateur"
        }
    ]
)

# Les protections s'ajoutent de la dernière consultée à la première. Une demande rencontre donc :
# suivi, total de l'adresse, création d'appareil, numéro d'appareil, débit de l'appelant, taille, parcours.

# Au plus près des routes : il ne note que les demandes arrivées jusqu'à elles
app.add_middleware(Observateur)

# Couper les envois énormes avant de les lire : 1 Mo de marge pour l'enveloppe du formulaire
app.add_middleware(
    LimiteTaille, photos=face.MAX_IMAGE_SIZE + 1024 * 1024, texte=256 * 1024, routes_photos=re.compile(r"/face/|/cahiers/[^/]+/photos$")
)

par_appelant = Debit(RateLimitItemPerMinute(settings.DEBIT_PAR_MINUTE))
# Les fichiers de la page ne comptent que pour l'adresse : un Wi-Fi partagé la bloquerait en quelques ouvertures
app.add_middleware(
    LimiteDebit, debit=par_appelant, cle=lambda scope: None if est_la_page(scope) else cle_appelant(scope)
)

# Avant le débit de l'appelant : un numéro doit être vérifié pour compter à sa place
app.add_middleware(ControleAppareil)

# Sans cette limite, il suffirait de créer un nouvel appareil toutes les 30 demandes
creations = Debit(RateLimitItemPerHour(settings.APPAREILS_PAR_HEURE))
app.add_middleware(LimiteDebit, debit=creations, cle=cle_creation)

par_adresse = Debit(RateLimitItemPerMinute(settings.DEBIT_PAR_MINUTE_ADRESSE))
app.add_middleware(LimiteDebit, debit=par_adresse, cle=cle_adresse)

DEBITS = (par_appelant, creations, par_adresse, cahiers.CREATIONS, cahiers.RECUPERATIONS)

# Toujours en dernier : il entoure tout, donc même un refus porte un numéro de demande
app.add_middleware(Suivi)

# Inclusion des routes
app.include_router(face.router)
app.include_router(vivant.router)
app.include_router(appareil.router)
app.include_router(cahiers.router)
app.include_router(pages.router)
app.include_router(photos.router)
app.include_router(parcours.router)
app.mount(ADRESSE, PageDuCahier(), name="application")
brancher(app)
app.add_exception_handler(RequestValidationError, saisie_refusee)


# --- ROUTES DE SANTÉ ---

@app.get(
    "/",
    tags=["Santé"],
    summary="Vérifier que l'API est en ligne",
    response_description="Message de confirmation"
)
async def root() -> dict[str, str]:
    """
    Endpoint racine pour vérifier rapidement que l'API répond.

    **Utilisation :**
    ```bash
    curl http://localhost:8000/
    ```

    **Réponse attendue :**
    ```json
    {
      "message": "API Vision Afrique Éthique en ligne."
    }
    ```
    """
    return {"message": "API Vision Afrique Éthique en ligne."}


@app.get(
    "/health",
    tags=["Santé"],
    summary="Vérifier l'état détaillé de l'API",
    response_description="Statut détaillé de l'API et de ses dépendances"
)
async def health_check() -> dict[str, str | bool]:
    """
    Vérifie l'état de santé de l'API et de ses composants.

    **Utilisation :**
    ```bash
    curl http://localhost:8000/health
    ```

    **Réponse attendue :**
    ```json
    {
      "status": "healthy",
      "model_loaded": false,
      "lazy_loading": true,
      "version": "1.0.0"
    }
    ```

    **Champs :**
    - `status` : `"healthy"` si tout fonctionne
    - `model_loaded` : `true` si les modèles de visage sont chargés en mémoire
    - `lazy_loading` : `true` si lazy loading est activé (modèle se charge au 1er appel)
    - `version` : Version actuelle de l'API

    **Codes de statut :**
    - `200` : API opérationnelle
    - `503` : API en maintenance
    """
    from services.face_extractor import MODELE

    return {
        "status": "healthy",
        "model_loaded": MODELE is not None,
        "lazy_loading": settings.LAZY_LOAD_MODEL,
        "version": "1.0.0"
    }
