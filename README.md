# 🌍 FaceAuth API

> **API de vision open source, en reconstruction**
> 
> Construite en Afrique, pour le monde entier.

[![Python](https://img.shields.io/badge/python-3.12-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.168-green)](https://fastapi.tiangolo.com)
[![License](https://img.shields.io/badge/license-MIT-blue)](https://opensource.org/licenses/MIT)

---

## 🚧 État du projet

Projet en reconstruction, **pas prêt pour la production**. Trois modules sont prévus :
1. **Cahier vers données** : photographier un cahier de ventes et obtenir des lignes vérifiables ([logique métier](./docs/metier/cahier.md)). À construire.
2. **Visage** : l'API décrite ci-dessous, à réparer.
3. **Preuve de vie** : après le module visage.

> ⚠️ **Limite connue (E-001)** : `/face/match` ne reconnaît que le **fichier identique**. Une autre photo de la même personne, ou la même photo recompressée, est refusée. **Ne pas l'utiliser pour un paiement, une authentification ou un contrôle d'accès.** Il n'y a pas non plus de détection de vivacité.

Suivi : [tâches](./TASKS.md), [décisions](./DECISIONS.md), [erreurs connues](./ERRORS.md).

---

## 🎯 Vision

FaceAuth est un **moteur de reconnaissance faciale** conçu pour être :
- ✅ **Privacy-First** : Aucune image ni empreinte conservée après traitement
- ✅ **Sécurisé** : Tokens cryptographiques irréversibles (Argon2)
- ✅ **Open Source** : Code transparent, auditable par tous
- ✅ **Modulaire** : Architecture propre et extensible
- ✅ **Accessible** : Auto-hébergeable

---

## 🚀 Démarrage Rapide (5 minutes)

### Prérequis

- Python 3.12+
- 2 GB RAM minimum
- Linux, macOS ou Windows

### Installation
```bash
# 1. Cloner le projet
git clone https://github.com/Jorgo69/vision-afrique-ethique-python3.git
cd vision-afrique-ethique-python3

# 2. Créer l'environnement virtuel
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# ou : venv\Scripts\activate  # Windows

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Télécharger les modèles de visage (39 Mo, une seule fois)
python -m services.modeles

# 5. Configurer les secrets
cp .env.example .env
# Éditez .env : l'API refuse de démarrer sans deux secrets de 32 caractères
# et refuse les secrets d'exemple quand ENVIRONMENT=production

# 6. Lancer l'API
uvicorn app:app --reload --no-proxy-headers --no-access-log
```

🎉 **L'API tourne maintenant sur http://localhost:8000**

📖 **Documentation interactive** : http://localhost:8000/docs

---

## 📋 Utilisation

Aucun usage réel n'est recommandé tant que E-001 est ouvert. L'API sert aujourd'hui à expérimenter :
```python
import requests

URL = "http://localhost:8000"

# Créer un token à partir d'une photo
with open("photo.jpg", "rb") as f:
    reponse = requests.post(f"{URL}/face/tokenize", files={"image": ("photo.jpg", f, "image/jpeg")})
token = reponse.json()["token"]

# Comparer : vrai seulement avec exactement le même fichier
with open("photo.jpg", "rb") as f:
    reponse = requests.post(
        f"{URL}/face/match",
        files={"image": ("photo.jpg", f, "image/jpeg")},
        data={"token_reference": token},
    )
print(reponse.json()["match_found"])
```

---

## 🔌 Endpoints Principaux

### POST `/face/tokenize`
Génère un token sécurisé (à stocker en BDD).

**Requête :**
```bash
curl -X POST "http://localhost:8000/face/tokenize" \
  -F "image=@photo.jpg"
```

**Réponse :**
```json
{
  "status": "success",
  "token": "$argon2id$v=19$m=65536,t=2,p=4$..."
}
```

L'empreinte brute n'est pas renvoyée par cette route.

---

### POST `/face/match`
Vérifie si un **fichier** correspond à un token (voir la limite E-001 plus haut).

**Requête :**
```bash
curl -X POST "http://localhost:8000/face/match" \
  -F "image=@photo.jpg" \
  -F "token_reference=$argon2id$v=19$..."
```

**Réponse :**
```json
{
  "status": "success",
  "match_found": true,
  "detail": "Correspondance d'identité vérifiée avec succès."
}
```

---

## 🛡️ Codes d'Erreur

Toutes les erreurs suivent ce format :
```json
{
  "detail": {
    "error": {
      "code": "NO_FACE_DETECTED",
      "message": "Aucun visage détecté dans l'image",
      "details": "Assurez-vous que le visage est visible..."
    }
  }
}
```

### Liste Complète

| Code | Description |
|------|-------------|
| `NO_FACE_DETECTED` | Aucun visage détecté |
| `IMAGE_TOO_LARGE` | Image > 10 MB |
| `IMAGE_DIMENSIONS_TOO_LARGE` | Image > 50 mégapixels |
| `IMAGE_CORRUPTED` | Fichier illisible |
| `INVALID_IMAGE_FORMAT` | Format non supporté |
| `IMAGE_TOO_SMALL` | Dimensions < 200x200 |
| `MULTIPLE_FACES` | Plusieurs visages, passants compris |
| `FACE_TOO_SMALL` | Visage de moins de 40 pixels de large |
| `FACE_BLURRY` | Visage flou |
| `INVALID_TOKEN_FORMAT` | Token mal formé |
| `TOKEN_VERIFICATION_FAILED` | Pas de correspondance |
| `MODEL_NOT_LOADED` | Modèle non initialisé |
| `TOO_MANY_REQUESTS` | Trop de demandes pour cet appareil ou cette adresse |
| `SERVER_BUSY` | Trop d'analyses en attente |
| `INTERNAL_ERROR` | Erreur inattendue |
| `INVALID_DEVICE_ID` | Numéro d'appareil faux, à redemander |

📖 [Documentation complète des erreurs](./docs/api/API.md#codes-derreur)

---

## 🧪 Tests
```bash
# Lancer tous les tests
pytest -v

# Tests avec couverture
pytest --cov=services --cov=api --cov=core

# Tests d'un module spécifique
pytest tests/test_moteur_visage.py -v
```

Mode d'emploi complet : [tests](./tests/README.md) et [tests HTTP](./tests/http/README.md). Résultats datés : [TASKS.md](./TASKS.md).

---

## 📁 Architecture
```
vision-afrique-ethique/
├── api/endpoints/     # Routes HTTP
├── core/              # Configuration, schémas, erreurs
├── services/          # Analyse d'image
├── modeles/           # Modèles de visage, téléchargés, hors du dépôt
├── tests/             # Tests automatiques, dont http/ (hurl)
├── docs/              # Documentation, dont metier/
├── aidd_docs/         # Plans de développement
├── app.py             # Point d'entrée
├── security.py        # Hachage Argon2
├── DECISIONS.md       # Choix et raisons
├── TASKS.md           # Progression
└── ERRORS.md          # Erreurs connues
```

---

## 🐳 Docker
```bash
# Build
docker build -t faceauth-api .

# Run : secrets lus dans .env, car en changer rend les anciens tokens inutilisables
docker run -p 8000:8000 --env-file .env faceauth-api
```

---

## 🔒 Sécurité

### Ce que Nous Faisons

✅ **Hachage Argon2id** des empreintes dans `/face/tokenize`
✅ **Images non conservées** après traitement
✅ **Journaux sans donnée personnelle** : ni âge, ni genre, ni adresse réseau
✅ **Validation stricte** : taille, format, dimensions
✅ **Photos trompeuses refusées** : plusieurs visages, visage trop petit ou flou
✅ **Envois limités** : 30 demandes par minute et par appareil, avec un total par adresse
✅ **Secrets obligatoires** : démarrage refusé s'ils sont absents, faibles ou publics

### Ce qui Manque

❌ **Authentification** : l'API est ouverte à tous
❌ **Détection de vivacité** : une photo imprimée n'est pas détectée

### Ce que Vous Devez Faire

⚠️ **Changez les secrets** dans `.env`  
⚠️ **Utilisez HTTPS** en production  
⚠️ **Ne loggez JAMAIS** les images ou embeddings  
⚠️ **Rotez les secrets** régulièrement

---

## 🤝 Contribution

Nous accueillons toutes les contributions !

1. **Fork** le projet
2. **Créez** une branche (`git checkout -b feature/AmazingFeature`)
3. **Committez** (`git commit -m 'Add AmazingFeature'`)
4. **Pushez** (`git push origin feature/AmazingFeature`)
5. **Ouvrez** une Pull Request

---

## 📄 Licence

Ce projet est sous licence **MIT**. Les modèles de visage ont la leur : YuNet (MIT) et SFace (Apache-2.0). OpenCV ne dit pas sur quelles photos SFace a été entraîné, point à éclaircir avant un usage commercial (D-046).

---

## 👨‍💻 Auteur

**Ibrahim**  
Développeur Full-Stack | Bénin 🇧🇯

- GitHub: [@Jorgo69](https://github.com/Jorgo69)

---

## 🙏 Remerciements

- [OpenCV Zoo](https://github.com/opencv/opencv_zoo) pour les modèles YuNet et SFace
- [FastAPI](https://fastapi.tiangolo.com) pour le framework
- La communauté open source africaine 🌍

---

## 🗺️ Roadmap

Voir [TASKS.md](./TASKS.md).

---

**⭐ Si ce projet vous aide, donnez-lui une étoile !**


---

📖 **[Documentation API complète](./docs/api/API.md)** - Tous les détails, codes d'erreur et exemples
