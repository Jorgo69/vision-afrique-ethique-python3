"""
Point d'entrée de l'API : cycle de vie, documentation OpenAPI et routes de santé.

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 22:06
"""
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

# Import du routeur
from api.endpoints import face

# Import de la configuration et du logger
from core.config import settings
from core.logger import setup_logger
from services.debit import Debit, LimiteDebit
from services.face_extractor import preload_model
from services.taille_requete import LimiteTaille

logger = setup_logger(__name__)

# --- GESTION DU LIFECYCLE ---

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """
    Gère le cycle de vie de l'application.

    Startup:
    - Si LAZY_LOAD_MODEL=False: charge le modèle immédiatement (ancien comportement)
    - Si LAZY_LOAD_MODEL=True: le modèle se chargera au 1er appel API (économise RAM)

    Shutdown:
    - Nettoie les ressources
    """
    # =============== STARTUP ===============
    logger.info("🚀 Démarrage de l'application FaceAuth API...")
    logger.info(f"Environnement: {settings.ENVIRONMENT}")
    logger.info(f"Lazy loading: {settings.LAZY_LOAD_MODEL}")

    try:
        # Optionnel: pré-charge le modèle selon la config
        preload_model()
        logger.info("✅ Application démarrée avec succès !")

    except Exception as e:
        logger.error(f"❌ Erreur au démarrage: {e}")
        # Ne pas crasher l'app au startup avec lazy loading
        # Le modèle se chargera à la première requête
        if not settings.LAZY_LOAD_MODEL:
            raise

    yield  # L'application tourne ici

    # =============== SHUTDOWN ===============
    logger.info("🛑 Arrêt : Nettoyage des ressources...")
    # Note: InsightFace n'a pas besoin de cleanup spécial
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
    description="""
## API de Reconnaissance Faciale Privacy-First

**FaceAuth** est un moteur de reconnaissance faciale open source conçu pour :

- ✅ **Protéger la vie privée** : Aucune image ni empreinte conservée après traitement
- ✅ **Sécuriser les données** : Tokens cryptographiques Argon2 irréversibles
- ✅ **Faciliter l'intégration** : API REST simple et bien documentée
- ✅ **Open Source** : Code transparent, auditable par tous

---

> ⚠️ **Limite connue (E-001)** : `/face/match` ne reconnaît que le **fichier identique**. Une autre photo de la même personne, ou la même photo recompressée, est refusée. **Ne pas l'utiliser pour un paiement, une authentification ou un contrôle d'accès.** Il n'y a pas non plus de détection de vivacité.

---

### 🚀 Démarrage Rapide

**Workflow en 3 étapes :**

1. **Enregistrement** : Tokeniser un visage avec `POST /face/tokenize`
2. **Stockage** : Sauvegarder le token en base de données
3. **Comparaison** : `POST /face/match`, avec la limite ci-dessus

---

### 📖 Documentation

- [Guide API complet](https://github.com/Jorgo69/vision-afrique-ethique-python3/blob/dev/docs/api/API.md)
- [Code source](https://github.com/Jorgo69/vision-afrique-ethique-python3)

---

### 🔒 Sécurité

⚠️ **Important avant déploiement :**
- Changez les secrets dans `.env`
- Utilisez HTTPS en production
- Lancez uvicorn avec `--no-proxy-headers`, sinon la limite de débit peut être contournée
- N'exposez pas `/face/extract` : elle renvoie l'empreinte brute
- Ne loggez JAMAIS les images

---

### 📞 Support

- **GitHub Issues** : [Signaler un bug](https://github.com/Jorgo69/vision-afrique-ethique-python3/issues)
""",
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
            "name": "Extraction",
            "description": "Extraction de features biométriques (âge, genre, embedding) et génération de tokens sécurisés"
        }
    ]
)

# Couper les envois énormes avant de les lire : 1 Mo de marge pour l'enveloppe du formulaire
app.add_middleware(LimiteTaille, maximum=face.MAX_IMAGE_SIZE + 1024 * 1024)

# Ajouté en dernier, donc consulté en premier : une adresse bloquée ne fait rien lire
debit = Debit(settings.DEBIT_PAR_MINUTE)
app.add_middleware(LimiteDebit, debit=debit)

# Inclusion des routes
app.include_router(face.router)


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
    - `model_loaded` : `true` si le modèle InsightFace est chargé en mémoire
    - `lazy_loading` : `true` si lazy loading est activé (modèle se charge au 1er appel)
    - `version` : Version actuelle de l'API

    **Codes de statut :**
    - `200` : API opérationnelle
    - `503` : API en maintenance
    """
    from services.face_extractor import INSIGHTFACE_MODEL

    return {
        "status": "healthy",
        "model_loaded": INSIGHTFACE_MODEL is not None,
        "lazy_loading": settings.LAZY_LOAD_MODEL,
        "version": "1.0.0"
    }
