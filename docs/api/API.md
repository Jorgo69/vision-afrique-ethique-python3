# 📖 Documentation API FaceAuth

> Guide complet des endpoints, paramètres et codes d'erreur

**Version :** 1.0.0  
**Base URL :** `http://localhost:8000` (développement)  
**Format :** JSON  
**Authentification :** Aucune

---

## Table des Matières

1. [Informations Générales](#informations-générales)
2. [Endpoints](#endpoints)
   - [Health Checks](#health-checks)
   - [Tokenization](#tokenization)
   - [Matching](#matching)
3. [Codes d'Erreur](#codes-derreur)
4. [Exemples d'Intégration](#exemples-dintégration)
5. [Limites et Quotas](#limites-et-quotas)

---

## Informations Générales

### Format des Réponses

**Succès (2xx) :**
```json
{
  "status": "success",
  "data": { ... }
}
```

**Erreur (4xx, 5xx) :**
```json
{
  "detail": {
    "error": {
      "code": "ERROR_CODE",
      "message": "Message principal",
      "details": "Détails supplémentaires et recommandations"
    }
  }
}
```

### Headers Requis
```http
Content-Type: multipart/form-data
```

### Limites de Sécurité

| Paramètre | Limite |
|-----------|--------|
| Taille max image | 10 MB |
| Formats acceptés | JPEG, PNG, WebP |
| Dimensions minimales | 200x200 pixels |
| Dimensions maximales | 50 mégapixels |
| Débit et file d'attente | Voir [Limites et Quotas](#limites-et-quotas) |

### Numéro de Demande

Chaque réponse, même en erreur, porte un en-tête `X-Request-ID`. Gardez-le pour signaler un problème : il permet de retrouver la demande dans les journaux. L'API le crée toujours elle-même et ignore celui que vous envoyez.

### Numéro d'Appareil

Il distingue deux appareils derrière la même adresse. L'en-tête est facultatif.

1. Au premier lancement, l'application appelle `POST /appareils` et garde le `device_id` reçu.
2. Elle l'envoie ensuite dans `X-Device-ID` à chaque appel.
3. Si elle reçoit 401 `INVALID_DEVICE_ID`, elle recommence à l'étape 1.

```bash
curl -X POST http://localhost:8000/appareils
curl -X POST http://localhost:8000/face/tokenize -H "X-Device-ID: a1..." -F "image=@photo.jpg"
```

Ce numéro n'est pas un mot de passe et ne donne accès à rien. Il ne contient aucune information sur le téléphone.

---

## Endpoints

### Health Checks

#### GET `/`

Vérifie que l'API est en ligne.

**Requête :**
```bash
curl http://localhost:8000/
```

**Réponse (200 OK) :**
```json
{
  "message": "API Vision Afrique Éthique en ligne."
}
```

---

#### GET `/health`

Vérifie l'état détaillé de l'API.

**Requête :**
```bash
curl http://localhost:8000/health
```

**Réponse (200 OK) :**
```json
{
  "status": "healthy",
  "model_loaded": true,
  "version": "1.0.0"
}
```

**Champs :**
- `status` : `"healthy"` ou `"unhealthy"`
- `model_loaded` : `true` si les modèles de visage sont chargés en mémoire
- `version` : Version de l'API

---

> `/face/extract` a été retirée le 27/12/2026, avec l'âge et le genre (D-043).

### Tokenization

#### POST `/face/tokenize`

Crée un token : l'empreinte du visage, chiffrée. L'API ne garde rien.

> ⚠️ **Limites** : sans preuve de vie, la photo d'une photo passe. **Ne pas s'en servir seul pour un paiement, une authentification ou un contrôle d'accès.** Sur des photos publiques, la bonne personne est refusée 1,7 fois sur 100 et un inconnu accepté 1 fois sur 4 300 environ. **Pas encore mesuré sur des visages africains**, où les erreurs peuvent être plus fréquentes.

##### Paramètres

| Nom | Type | Requis | Description |
|-----|------|--------|-------------|
| `image` | File | ✅ Oui | Image JPEG, PNG ou WebP (max 10MB) |

##### Exemple de Requête

**cURL :**
```bash
curl -X POST "http://localhost:8000/face/tokenize" \
  -F "image=@photo.jpg"
```

**Python :**
```python
import requests

with open("photo.jpg", "rb") as f:
    response = requests.post(
        "http://localhost:8000/face/tokenize",
        files={"image": f}
    )

token = response.json()["token"]
# Stockez ce token en BDD : users.face_token = token
```

##### Réponse (200 OK)
```json
{
  "status": "success",
  "token": "v1.sface-2021dec.3f9a1c07.Qm9uam91ci..."
}
```

**Champs :**
- `status` : `"success"`
- `token` : version, modèle, repère de clé et empreinte chiffrée, séparés par des points. 405 caractères : prévoir une colonne de type texte

**⚠️ Important :**
- L'empreinte brute n'est **jamais** renvoyée
- Le token est **chiffré** : illisible sans la clé du serveur, mais cela reste une donnée biométrique
- Deux appels avec la même photo donnent deux tokens différents : ne pas les comparer entre eux, utiliser `/face/match`

##### Codes d'Erreur Possibles

| Code HTTP | Code Erreur | Description |
|-----------|-------------|-------------|
| 400 | `NO_FACE_DETECTED` | Aucun visage dans l'image |
| 400 | `MULTIPLE_FACES` | Plusieurs visages, passants compris |
| 400 | `FACE_TOO_SMALL` | Visage de moins de 40 pixels de large |
| 400 | `FACE_BLURRY` | Visage flou |
| 400 | `IMAGE_TOO_LARGE` | Image > 10 MB |
| 400 | `IMAGE_DIMENSIONS_TOO_LARGE` | Image > 50 mégapixels |
| 400 | `IMAGE_CORRUPTED` | Fichier illisible |
| 400 | `INVALID_IMAGE_FORMAT` | Format non supporté |
| 400 | `IMAGE_TOO_SMALL` | Dimensions < 200x200 |
| 422 | `MISSING_IMAGE` | Paramètre `image` manquant |
| 500 | `MODEL_NOT_LOADED` | Modèles absents ou en panne |
| 500 | `EXTRACTION_FAILED` | Erreur inattendue |

---

### Matching

#### POST `/face/match`

Dit si une photo et un token viennent de la même personne. La ressemblance exacte n'est jamais donnée : elle aiderait à fabriquer un faux visage.

> ⚠️ **Limites** : sans preuve de vie, la photo d'une photo passe. **Ne pas s'en servir seul pour un paiement, une authentification ou un contrôle d'accès.** Sur des photos publiques, la bonne personne est refusée 1,7 fois sur 100 et un inconnu accepté 1 fois sur 4 300 environ. **Pas encore mesuré sur des visages africains**, où les erreurs peuvent être plus fréquentes.

##### Paramètres

| Nom | Type | Requis | Description |
|-----|------|--------|-------------|
| `image` | File | ✅ Oui | Image du visage à vérifier |
| `token_reference` | String | ✅ Oui | Token reçu de `/face/tokenize` |

##### Exemple de Requête

**cURL :**
```bash
curl -X POST "http://localhost:8000/face/match" \
  -F "image=@photo_verification.jpg" \
  -F "token_reference=v1.sface-2021dec.3f9a1c07.Qm9uam91ci..."
```

**Python (Workflow Complet) :**
```python
import requests

# Étape 1 : Enregistrement (une seule fois)
with open("selfie_enregistrement.jpg", "rb") as f:
    response = requests.post(
        "http://localhost:8000/face/tokenize",
        files={"image": f}
    )
reference_token = response.json()["token"]

# Stockez reference_token en BDD
# Ex: db.users.update({"id": user_id}, {"face_token": reference_token})

# Étape 2 : Vérification, avec une autre photo
with open("selfie_verification.jpg", "rb") as f:
    response = requests.post(
        "http://localhost:8000/face/match",
        files={"image": f},
        data={"token_reference": reference_token}
    )

result = response.json()
if result["match_found"]:
    print("✅ Même personne")
else:
    print("❌ Autre personne")
```

**PHP (Laravel) :**
```php
// Récupérer le token depuis la BDD
$user = User::find($userId);
$referenceToken = $user->face_token;

// Vérifier
$response = Http::attach('image', $imageContent, 'selfie.jpg')
    ->post('http://localhost:8000/face/match', [
        'token_reference' => $referenceToken
    ]);

if ($response->json()['match_found']) {
    // Même personne : à utiliser en plus d'un mot de passe
}
```

##### Réponse (200 OK)

**Match Trouvé :**
```json
{
  "status": "success",
  "match_found": true,
  "detail": "Correspondance trouvée : les deux visages se ressemblent assez."
}
```

**Pas de Match :**
```json
{
  "status": "success",
  "match_found": false,
  "detail": "Le visage ne correspond pas au token de référence."
}
```

##### Codes d'Erreur Possibles

Mêmes codes que `/face/tokenize` + :

| Code HTTP | Code Erreur | Description |
|-----------|-------------|-------------|
| 400 | `INVALID_TOKEN` | Token abîmé, modifié, ou créé avec une clé inconnue |
| 422 | `MISSING_TOKEN` | Paramètre manquant |

---

## Codes d'Erreur

### Format Standard
```json
{
  "detail": {
    "error": {
      "code": "ERROR_CODE",
      "message": "Message principal",
      "details": "Détails et recommandations"
    }
  }
}
```

### Liste Complète

#### Erreurs d'Image (400)

##### `NO_FACE_DETECTED`

**Message :** "Aucun visage détecté dans l'image"

**Détails :**
```
Assurez-vous que :
- Le visage est visible et bien cadré
- L'image est bien éclairée
- La personne est assez proche de l'appareil
```

**Solutions :**
- Améliorer la qualité de l'image
- Cadrer le visage correctement
- Augmenter la luminosité

---

##### `IMAGE_TOO_LARGE`

**Message :** "Image trop volumineuse"

**Détails :**
```
Taille maximale autorisée : 10 MB.
Compressez l'image ou réduisez sa résolution.
```

**Solutions :**
- Compresser l'image (JPEG qualité 85%)
- Réduire la résolution (1920x1080 max recommandé)

---

##### `IMAGE_DIMENSIONS_TOO_LARGE`

**Message :** "Dimensions de l'image trop grandes"

**Détails :**
```
Maximum : 50 mégapixels, par exemple 8660 x 5773.
Réduisez les dimensions ou reprenez la photo.
```

---

##### `IMAGE_CORRUPTED`

**Message :** "Image corrompue ou illisible"

**Détails :**
```
Le fichier ne peut pas être décodé.
Vérifiez que c'est une image valide (JPEG, PNG, WebP).
```

**Solutions :**
- Vérifier l'intégrité du fichier
- Réenregistrer l'image dans un format supporté

---

##### `INVALID_IMAGE_FORMAT`

**Message :** "Format d'image non supporté"

**Détails :**
```
Formats acceptés : JPEG (.jpg, .jpeg), PNG (.png), WebP (.webp)
```

**Solutions :**
- Convertir l'image en JPEG ou PNG

---

##### `IMAGE_TOO_SMALL`

**Message :** "Image trop petite"

**Détails :**
```
Dimensions minimales : 200x200 pixels.
Utilisez une image de meilleure qualité.
```

**Solutions :**
- Utiliser une image de résolution supérieure

---

##### `MULTIPLE_FACES`

**Message :** "Plusieurs visages dans l'image"

L'API ne choisit pas à votre place : elle pourrait enregistrer la mauvaise personne. Reprenez la photo avec une seule personne, sans passant derrière elle, ou recadrez l'image.

---

##### `FACE_TOO_SMALL`

**Message :** "Visage trop petit"

Rapprochez-vous de l'appareil. Le visage doit mesurer au moins 40 pixels de large.

---

##### `FACE_BLURRY`

**Message :** "Visage flou"

Deux inconnus flous se ressemblent trop. Essuyez l'objectif, tenez l'appareil sans bouger et reprenez la photo avec plus de lumière.

---

#### Erreurs de Token (400, 422)

##### `INVALID_TOKEN`

**Message :** "Token invalide"

L'API n'a pas créé ce token tel quel : il est abîmé, modifié, ou vient d'une clé retirée ou d'un ancien modèle.

**Solutions :**
- Vérifier qu'il est copié et stocké en entier
- Sinon, demander une nouvelle photo et recréer un token avec `/face/tokenize`

---

#### Erreurs Serveur (500)

##### `MODEL_NOT_LOADED`

**Message :** "Reconnaissance de visage indisponible"

**Détails :**
```
Erreur serveur : les modèles ne répondent pas.
Réessayez plus tard, puis signalez le problème.
```

**Solutions :**
- Consulter les journaux avec le `X-Request-ID` de la réponse
- Relancer `python -m services.modeles`, puis l'API

---

##### `EXTRACTION_FAILED`

**Message :** "Échec de l'analyse du visage"

**Détails :**
```
Une erreur inattendue est survenue pendant le traitement.
```

**Solutions :**
- Réessayer avec une autre image
- Contacter le support si le problème persiste

---

##### `INTERNAL_ERROR`

**Message :** "Erreur inattendue". Réessayez, puis signalez le problème avec le `X-Request-ID` de la réponse.

---

#### Appareil (401)

##### `INVALID_DEVICE_ID`

**Message :** "Numéro d'appareil invalide". Demandez-en un nouveau avec `POST /appareils`.

---

#### Envois Massifs (429, 503)

Ces deux réponses portent un en-tête `Retry-After` : le nombre de secondes à attendre avant de réessayer.

##### `TOO_MANY_REQUESTS` (429)

**Message :** "Trop de demandes". Trop de demandes pour cet appareil ou cette adresse, ou trop d'appareils créés.

##### `SERVER_BUSY` (503)

**Message :** "Service occupé". Trop d'analyses sont déjà en attente, au total ou pour vous. Attendez la réponse à une photo avant d'en envoyer plus de 3.

---

## Exemples d'Intégration

### Scénario : Vérification du Visage, en plus d'un mot de passe

Le visage ne suffit pas seul : une photo imprimée passerait.

**Backend (Node.js + Express) :**
```javascript
const express = require('express');
const FormData = require('form-data');
const axios = require('axios');
const app = express();

// Enregistrement d'un utilisateur
app.post('/register', upload.single('selfie'), async (req, res) => {
  const form = new FormData();
  form.append('image', req.file.buffer, 'selfie.jpg');
  
  const response = await axios.post(
    'http://localhost:8000/face/tokenize',
    form,
    { headers: form.getHeaders() }
  );
  
  const token = response.data.token;
  
  // Sauvegarder en BDD
  await User.create({
    email: req.body.email,
    face_token: token
  });
  
  res.json({ success: true });
});

// Connexion d'un utilisateur
app.post('/login', upload.single('selfie'), async (req, res) => {
  const user = await User.findOne({ email: req.body.email });
  // Vérifier d'abord le mot de passe
  if (!user || !(await user.verifierMotDePasse(req.body.password))) {
    return res.status(401).json({ error: 'Identité non vérifiée' });
  }
  
  const form = new FormData();
  form.append('image', req.file.buffer, 'selfie.jpg');
  form.append('token_reference', user.face_token);
  
  const response = await axios.post(
    'http://localhost:8000/face/match',
    form,
    { headers: form.getHeaders() }
  );
  
  if (response.data.match_found) {
    // Créer une session
    req.session.userId = user.id;
    res.json({ success: true, message: 'Authentifié' });
  } else {
    res.status(401).json({ error: 'Identité non vérifiée' });
  }
});
```

---

## Limites et Quotas

| Limite | Valeur | Notes |
|--------|--------|-------|
| Demandes par minute | 30 | Par appareil, ou par adresse sans `X-Device-ID` |
| Demandes par minute, total | 300 | Par adresse, tous appareils compris |
| Analyses en attente | 3 | Par appareil, ou par adresse sans `X-Device-ID` |
| Analyses en attente, total | 15 | Par adresse, tous appareils compris |
| Appareils créés par heure | 20 | Par adresse |
| Taille max image | 10 MB | Compresser si nécessaire |
| Analyses en attente, toute l'API | 20 | Au-delà : 503 `SERVER_BUSY` |

`/` et `/health` ne sont jamais limités. Toutes ces valeurs se règlent dans `.env`.

---

## Support

**Questions :** ouvrez une issue sur [GitHub](https://github.com/Jorgo69/vision-afrique-ethique-python3/issues)

---

**Dernière mise à jour :** 27 Décembre 2026