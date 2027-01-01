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
1. **Cahier vers données** : photographier un cahier de ventes et obtenir des lignes vérifiables ([logique métier](./docs/metier/cahier.md)). La saisie à la main, la validation, les dettes et l'export fonctionnent ([mode d'emploi](./docs/api/API.md#cahier)), depuis un téléphone aussi : [page du cahier](./client/cahier/README.md). La lecture de la photo fonctionne, mais n'a été essayée que sur des pages artificielles : chaque somme lue est à confirmer.
2. **Visage** : l'API décrite ci-dessous. Elle reconnaît une personne sur deux photos différentes.
3. **Preuve de vie** : quatre photos, la tête tournée dans un ordre tiré au hasard. Fonctionne ; reste à mesurer avec de vraies personnes et de vraies attaques. Une voix et l'image en direct guident la personne (`/face/guide`). À essayer avec sa caméra : [page de capture](./client/preuve-de-vie/README.md).

Exemple qui réunit les trois : [contrôle d'identité](./docs/api/API.md#contrôle-didentité), une pièce comparée à la personne présente. Lecture essayée sur des pièces fictives et une vraie carte béninoise.

> ⚠️ **Limites** : `/face/tokenize` et `/face/match` acceptent la photo d'une photo. `/face/enregistrer` et `/face/verifier` l'arrêtent, mais pas une vidéo, plusieurs photos sous différents angles, un masque ou une fausse caméra. **Ne pas s'en servir seul pour un paiement, une authentification ou un contrôle d'accès.** Sur des photos publiques, la bonne personne est refusée 1,7 fois sur 100 et un inconnu accepté 1 fois sur 4 300 environ. **Pas encore mesuré sur des visages africains**, où les erreurs peuvent être plus fréquentes.

Suivi : [tâches](./TASKS.md), [décisions](./DECISIONS.md), [erreurs connues](./ERRORS.md).

---

## 🎯 Vision

FaceAuth est un **moteur de reconnaissance faciale** conçu pour être :
- ✅ **Privacy-First** : Aucune image ni empreinte conservée après traitement
- ✅ **Sécurisé** : Empreintes chiffrées (AES-256-GCM), illisibles sans la clé du serveur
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

# 4. Installer les modèles : la commande regarde la machine, conseille, et vous choisissez
python -m services.installer

# 5. Configurer les secrets
cp .env.example .env
# Éditez .env : l'API refuse de démarrer sans VISION_SECRET_PART1 et VISAGE_CLE
# En production, il faut aussi VISAGE_ACCES, la clé que vos serveurs envoient pour utiliser /face
# Créez chacun avec : python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# 6. Lancer l'API
uvicorn app:app --reload --no-proxy-headers --no-access-log
```

🎉 **L'API tourne maintenant sur http://localhost:8000**

📒 **Page du cahier** : http://localhost:8000/application/

📖 **Documentation interactive** : http://localhost:8000/docs

### Choisir le modèle de lecture

Le visage, la preuve de vie et les pièces d'identité marchent pareil partout. Seule la lecture des cahiers change :

| Choix | Mémoire du serveur | Disque | Temps par page | Écriture à la main |
|---|---|---|---|---|
| `leger` | 2 Go | 100 Mo | 5 à 8 secondes | 42 % de lettres fausses sur des notes |
| `precis` | 4 Go | 1,3 Go | 2 à 3 minutes, en arrière-plan | 6 % sur les mêmes notes |

Temps mesurés avec deux processeurs, sans carte graphique. Plus de mémoire ne rend pas la lecture plus rapide.

```bash
python -m services.installer --liste             # voir les choix et le conseil pour cette machine
python -m services.installer --lecture precis    # changer de modèle, puis redémarrer l'API
docker build --build-arg LECTURE=precis -t faceauth-api .
```
Après une mise à jour du projet, relancer la commande : elle garde le choix et ne télécharge que ce qui manque. `precis` demande Linux sur un processeur x86_64. Pour récupérer la place après être revenu à `leger`, supprimer `modeles/precis/`.

---

## 📋 Utilisation

Pour expérimenter, avec des photos de personnes qui sont d'accord :
```python
import requests

URL = "http://localhost:8000"

# Créer un token à partir d'une photo
with open("photo.jpg", "rb") as f:
    reponse = requests.post(f"{URL}/face/tokenize", files={"image": ("photo.jpg", f, "image/jpeg")})
token = reponse.json()["token"]

# Comparer avec une autre photo de la même personne
with open("autre_photo.jpg", "rb") as f:
    reponse = requests.post(
        f"{URL}/face/match",
        files={"image": ("autre_photo.jpg", f, "image/jpeg")},
        data={"token_reference": token},
    )
print(reponse.json()["match_found"])
```

---

## 🔌 Endpoints Principaux

### POST `/face/tokenize`
Crée un token : l'empreinte du visage, chiffrée. L'API ne garde rien, c'est à l'application de le conserver.

**Requête :**
```bash
curl -X POST "http://localhost:8000/face/tokenize" \
  -F "image=@photo.jpg"
```

**Réponse :**
```json
{
  "status": "success",
  "token": "v1.sface-2021dec.3f9a1c07.Qm9uam91ci..."
}
```

Deux appels avec la même photo donnent deux tokens différents. Le token reste une **donnée biométrique**.

---

### POST `/face/match`
Dit si une photo et un token viennent de la même personne, par oui ou par non (voir les limites plus haut).

**Requête :**
```bash
curl -X POST "http://localhost:8000/face/match" \
  -F "image=@photo.jpg" \
  -F "token_reference=v1.sface-2021dec.3f9a1c07.Qm9uam91ci..."
```

**Réponse :**
```json
{
  "status": "success",
  "match_found": true,
  "detail": "Correspondance trouvée : les deux visages se ressemblent assez."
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
| `INVALID_TOKEN` | Token abîmé, modifié, ou créé avec une clé inconnue |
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
├── identite/          # Lecture d'une pièce d'identité
├── modeles/           # Modèles de visage, téléchargés, hors du dépôt
├── tests/             # Tests automatiques, dont http/ (hurl)
├── docs/              # Documentation, dont metier/
├── aidd_docs/         # Plans de développement
├── app.py             # Point d'entrée
├── security.py        # Chiffrement et comparaison des empreintes
├── DECISIONS.md       # Choix et raisons
├── TASKS.md           # Progression
└── ERRORS.md          # Erreurs connues
```

---

## 🐳 Docker
```bash
# Build
docker build -t faceauth-api .

# Run : clé lue dans .env. La perdre rend tous les tokens inutilisables
docker run -p 8000:8000 --env-file .env -v cahiers:/app/donnees faceauth-api   # cahiers gardés dans un volume
```

---

## 🔒 Sécurité

### Ce que Nous Faisons

✅ **Empreintes chiffrées** en AES-256-GCM, avec changement de clé possible. Un token modifié est refusé
✅ **Images non conservées** après traitement
✅ **Journaux sans donnée personnelle** : ni âge, ni genre, ni adresse réseau
✅ **Validation stricte** : taille, format, dimensions
✅ **Photos trompeuses refusées** : plusieurs visages, visage trop petit ou flou
✅ **Envois limités** : 30 demandes par minute et par appareil, avec un total par adresse
✅ **Clé d'accès pour le visage**, obligatoire en production, et une clé par cahier
✅ **Secrets obligatoires** : démarrage refusé s'ils sont absents, faibles ou publics

### Ce qui Manque

❌ **Preuve de vie mesurée** : elle existe, mais n'a pas encore été essayée contre de vraies attaques
❌ **Mesure sur des visages africains** : à faire avec des volontaires

### Ce que Vous Devez Faire

⚠️ **Gardez une copie de `VISAGE_CLE`** en lieu sûr, jamais dans la base qui contient les tokens  
⚠️ **Gardez `VISAGE_ACCES` sur vos serveurs** : dans une page web ou une application, elle se retrouve
⚠️ **Utilisez HTTPS** en production  
⚠️ **Ne loggez JAMAIS** les images ou embeddings  
⚠️ **Empêchez de modifier un token** dans votre base : remplacer celui d'une personne par le sien permettrait de se faire passer pour elle  
⚠️ **Changez de clé** en cas de doute : mettez l'ancienne dans `VISAGE_CLES_ANCIENNES` le temps de recréer les tokens. Si elle a été volée, retirez-la et recréez tout

### Données Biométriques et Loi

Une empreinte chiffrée reste une donnée biométrique : avec la clé, le serveur peut la relire.

- **Accord explicite** : expliquez à quoi sert le visage, combien de temps le token est gardé, et comment le faire effacer. Proposez une autre solution à ceux qui refusent.
- **Au Bénin** : la loi 2017-20 interdit ces traitements sauf exceptions, dont l'accord explicite (article 394), et demande une autorisation préalable de l'Autorité de protection des données (article 407). Loi révisée en 2020, version révisée non lue : **à confirmer avec un juriste avant toute mise en ligne** (D-045).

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
- [RapidOCR](https://github.com/RapidAI/RapidOCR) et PaddleOCR pour la lecture des cahiers
- [FastAPI](https://fastapi.tiangolo.com) pour le framework
- La communauté open source africaine 🌍

---

## 🗺️ Roadmap

Voir [TASKS.md](./TASKS.md).

---

**⭐ Si ce projet vous aide, donnez-lui une étoile !**


---

📖 **[Documentation API complète](./docs/api/API.md)** - Tous les détails, codes d'erreur et exemples
