# 📖 Documentation API FaceAuth

> Guide complet des endpoints, paramètres et codes d'erreur

**Version :** 1.0.0  
**Base URL :** `http://localhost:8000` (développement)  
**Format :** JSON  
**Authentification :** `Authorization: Bearer <clé>`. Pour un cahier, la clé reçue à sa création. Pour le visage (`/face/…`), une des clés de `VISAGE_ACCES`, sinon 401 `FACE_ACCESS_DENIED`. En développement, `VISAGE_ACCES` vide laisse le visage ouvert

---

## Table des Matières

1. [Informations Générales](#informations-générales)
2. [Endpoints](#endpoints)
   - [Health Checks](#health-checks)
   - [Tokenization](#tokenization)
   - [Preuve de vie](#preuve-de-vie)
   - [Contrôle d'identité](#contrôle-didentité)
   - [Matching](#matching)
   - [Cahier](#cahier)
   - [Parcours](#parcours)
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

> ⚠️ **Limites** : cette route n'a pas de preuve de vie, donc la photo d'une photo passe. Préférer `/face/enregistrer` et `/face/verifier`. **Ne pas s'en servir seul pour un paiement, une authentification ou un contrôle d'accès.** Sur des photos publiques, la bonne personne est refusée 1,7 fois sur 100 et un inconnu accepté 1 fois sur 4 300 environ. **Pas encore mesuré sur des visages africains**, où les erreurs peuvent être plus fréquentes.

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

### Preuve de vie

La personne tourne la tête dans un ordre tiré au hasard. L'application prend une photo par mouvement et les envoie ensemble.

> ⚠️ **Ce que cela arrête** : une photo imprimée ou affichée sur un écran, même inclinée. **Ce que cela n'arrête pas** : une vidéo de la personne, plusieurs photos d'elle sous différents angles, un masque, ou une fausse caméra. **Ne pas s'en servir seul pour un paiement ou un accès.** Les essais avec de vraies personnes et de vraies attaques restent à faire.

#### 1. POST `/face/defis`

```json
{ "challenge": "d1.Jx0...", "moves": ["face", "droite", "gauche", "face"], "expires_in": 90 }
```
- `moves` : le sens de la tête pour chaque photo. **Gauche et droite de la personne**, à environ 40 degrés
- Un défi sert **une seule fois**, même après un échec, et pendant 90 secondes

**Ne jamais envoyer d'image en miroir.** Beaucoup de téléphones affichent la caméra avant inversée : gauche et droite seraient échangées.

#### 2. POST `/face/guide` (conseillé)

Dit en direct si l'image de la caméra est bonne. Sans lui, la personne n'apprend qu'à la fin que sa tête était mal placée : lors des premiers essais, 3 sur 15 seulement réussissaient.

```bash
curl -X POST http://localhost:8000/face/guide -H "X-Device-ID: a1..." -F "photo=@image.jpg"
```
```json
{ "problem": null, "direction": "gauche", "turn": 1.12, "sharpness": 2.4 }
```
- `problem` : `absent`, `plusieurs`, `loin`, `flou`, ou `null` si l'image est bonne
- `direction` : sens de la tête, ou `null` entre deux
- `turn` : part du mouvement faite, de 0 à 1 vers la gauche et de 0 à -1 vers la droite. Peut dépasser 1
- `sharpness` : netteté du visage, 1 à la limite acceptée

Pour chaque mouvement : l'annoncer, envoyer une image toutes les 300 ms, et s'arrêter quand `problem` est `null` et `direction` est le mouvement demandé. En juger alors deux autres : si aucune ne confirme le mouvement, continuer à chercher. Sinon, garder pour l'étape 3 **l'image même** au plus haut `sharpness` : une photo à peine nette fait refuser la bonne personne 2 fois sur 100, une photo bien nette presque jamais. Une personne qui tourne la tête ne voit plus l'écran : lui parler ou faire vibrer le téléphone.

- Arrêter si un côté n'est pas venu en 20 secondes, ou avant la fin du défi, puis proposer de recommencer. Chercher sans limite aide surtout une photo qu'on incline (D-076).
- Image de 2 Mo au plus. 960 pixels de côté suffisent.
- Limites à part : 240 images par minute et par appareil, 600 par adresse (`GUIDE_PAR_MINUTE`, `GUIDE_PAR_MINUTE_ADRESSE`). Un refus 429 ou 503 n'arrête pas le défi.
- Rien n'est gardé, et la personne n'est pas comparée.

Exemple complet : [client/preuve-de-vie/camera.js](../../client/preuve-de-vie/camera.js).

#### 3. POST `/face/enregistrer` ou `/face/verifier`

| Nom | Type | Requis | Description |
|-----|------|--------|-------------|
| `challenge` | String | ✅ Oui | Défi reçu, sans le modifier |
| `photos` | 4 fichiers | ✅ Oui | Une photo par mouvement, dans l'ordre. 10 Mo au total |
| `token_reference` | String | `/face/verifier` seulement | Token de la personne attendue |

```bash
curl -X POST http://localhost:8000/face/enregistrer -F "challenge=d1.Jx0..." \
  -F "photos=@1.jpg" -F "photos=@2.jpg" -F "photos=@3.jpg" -F "photos=@4.jpg"
```
`/face/enregistrer` répond comme `/face/tokenize`, et `/face/verifier` comme `/face/match`. Les tokens sont les mêmes.

##### Codes d'erreur
Mêmes codes que `/face/tokenize`, avec le champ `photo` : le numéro de la photo en cause, de 1 à 4. En plus :

| Code HTTP | Code Erreur | Description | Que faire |
|---|---|---|---|
| 400 | `WRONG_HEAD_POSITION` | La photo `photo` ne montre pas le mouvement demandé | Nouveau défi, montrer le mouvement à refaire |
| 400 | `DIFFERENT_PEOPLE` | Les photos ne montrent pas la même personne | Nouveau défi |
| 400 | `INVALID_CHALLENGE` | Défi modifié, ou créé avant un redémarrage de l'API | Nouveau défi |
| 400 | `CHALLENGE_EXPIRED` | Plus de 90 secondes | Nouveau défi |
| 400 | `CHALLENGE_ALREADY_USED` | Déjà envoyé | Nouveau défi |
| 422 | | Pas exactement 4 photos | Corriger l'envoi, le défi reste valable |

Une image illisible ou un token faux n'usent pas le défi.

---

### Contrôle d'identité

#### POST `/identite/verifier`

Dit si une pièce d'identité est bien celle de la personne présente. Trois contrôles en une demande : preuve de vie, ressemblance avec le portrait, lecture des lignes codées (celles remplies de `<`).

> ⚠️ **Ne reconnaît pas une fausse pièce bien imitée**, et a les mêmes limites que `/face/verifier`. Lecture essayée sur des pièces fictives et une seule vraie carte béninoise : **la mesure sur d'autres vraies pièces reste à faire**. Une pièce sans lignes codées donne toujours `a_verifier`.

| Nom | Type | Requis | Description |
|-----|------|--------|-------------|
| `challenge` | String | ✅ Oui | Défi reçu de `/face/defis` |
| `photos` | File × 4 | ✅ Oui | Une par mouvement, dans l'ordre |
| `piece` | File | ✅ Oui | Face avec le portrait, ou un PDF avec les deux faces. Tous les sens sont acceptés |
| `verso` | File | Non | L'autre face, si les lignes codées y sont. C'est le cas des cartes |

Tous les fichiers ensemble : 10 Mo au plus. Même clé d'accès que `/face`.

**Formats de `piece` et `verso`** : JPEG, PNG, WebP, PDF (deux pages au plus, sans mot de passe), HEIC (iPhone), AVIF, TIFF et BMP. Un scan TIFF ou BMP non compressé dépasse vite 10 Mo : préférer le PDF. Les `photos` du défi restent en JPEG, PNG ou WebP.

```json
{
  "verdict": "a_verifier",
  "raisons": ["piece_expiree"],
  "piece": {
    "format": "TD1", "emetteur": "UTO", "numero": "D23145890", "nom": "ERIKSSON", "prenoms": "ANNA MARIA",
    "nationalite": "UTO", "naissance": "1974-08-12", "sexe": "F", "expiration": "2012-04-15",
    "nom_coupe": false
  }
}
```

| Verdict | Quand | Que faire |
|---|---|---|
| `correspond` | Tout est lu, juste et valable | Continuer |
| `ne_correspond_pas` | `visage_different` | Nouvel essai, puis un humain |
| `a_verifier` | `visage_incertain`, `portrait_illisible`, `lignes_codees_illisibles` ou `piece_expiree` | **Un humain regarde** |

- Numéro et dates ont un chiffre de contrôle. **Le nom et les prénoms n'en ont pas** : les faire confirmer.
- `nom_coupe` : la pièce manque de place pour un nom long et l'a peut-être coupé. Ne pas le comparer lettre à lettre.
- Rien n'est conservé. `piece` vaut `null` si les lignes codées ne sont pas lues.
- Erreurs : celles de `/face/verifier`, et `PDF_REFUSED` pour un PDF protégé, abîmé ou de plus de deux pages. Un fichier refusé pour `piece` ou `verso` n'use pas le défi.

---

### Matching

#### POST `/face/match`

Dit si une photo et un token viennent de la même personne. La ressemblance exacte n'est jamais donnée : elle aiderait à fabriquer un faux visage.

> ⚠️ **Limites** : cette route n'a pas de preuve de vie, donc la photo d'une photo passe. Préférer `/face/enregistrer` et `/face/verifier`. **Ne pas s'en servir seul pour un paiement, une authentification ou un contrôle d'accès.** Sur des photos publiques, la bonne personne est refusée 1,7 fois sur 100 et un inconnu accepté 1 fois sur 4 300 environ. **Pas encore mesuré sur des visages africains**, où les erreurs peuvent être plus fréquentes.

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

## Cahier

Le système propose, le commerçant décide : rien n'entre dans les comptes sans validation.

### Ouvrir

Une page prête à l'emploi pour téléphone est servie sous `/application/`.

`POST /cahiers` répond `id`, `cle` et `code_secours`. **Ils ne sont montrés qu'une fois.** L'application garde la clé ; le commerçant note le code sur papier.

| Route | Rôle |
|---|---|
| `POST /cahiers` | Crée un cahier |
| `POST /cahiers/{id}/cle` | Change la clé |
| `POST /cahiers/{id}/secours` | Donne un nouveau code de secours |
| `POST /cahiers/{id}/recuperation` | Téléphone perdu : le code de secours donne une nouvelle clé |
| `POST /cahiers/recuperation` | Même chose avec le code seul : répond aussi `id`. C'est ce que fait la page du cahier |
| `DELETE /cahiers/{id}` | Efface tout le cahier, sans retour possible |

### En-têtes

- `Authorization: Bearer <clé>` : partout, sauf création et récupération.
- `Idempotency-Key` : obligatoire pour toute route ci-dessous qui change quelque chose. Une valeur nouvelle par action, **la même quand on renvoie** après une coupure : l'action n'est faite qu'une fois.

### Saisir et valider

| Route | Rôle |
|---|---|
| `POST /cahiers/{id}/pages` | Saisit une page (100 lignes au plus) |
| `GET /cahiers/{id}/pages`, `GET …/pages/{page}` | Relit les pages en attente |
| `PUT …/pages/{page}` | Remplace la page, avec sa `version` |
| `DELETE …/pages/{page}` | Jette une page en attente |
| `POST …/pages/{page}/validation` | Fait entrer toute la page dans les comptes, ou rien |

```json
{"lignes": [{"type": "vente", "date": "2026-12-27", "client": "Awa", "article": "riz",
             "quantite": "2", "prix": 15000, "total": 3000, "paye": 3000, "reste": 0}]}
```

Chaque ligne revient avec ses `constats` et ses `suggestions` (ici un total de 30 000). Un constat `a_corriger: true` demande une nouvelle valeur. Les autres s'acceptent à la validation, une liste par ligne :

```json
{"version": 2, "acceptes": [[]], "raisons_page": []}
```

### Photographier une page

`POST /cahiers/{id}/photos`, en `multipart/form-data`, champ `image` (JPEG, PNG ou WebP, 10 Mo au plus). Avec `Idempotency-Key`. Compter environ 4 secondes avec le modèle léger.

La réponse est une page en attente, comme après une saisie, avec en plus :

- `lu` : le texte lu, ligne par ligne. **Le montrer avec la photo** : une ligne peut avoir échappé à la lecture.
- `conseils` : `photo_floue` si une autre photo serait plus sûre.
- le constat `lecture_a_confirmer` sur chaque somme lue. Le commerçant l'accepte à la validation.

Pour compléter la page avec `PUT`, renvoyer `a_confirmer` tel quel, sauf pour les champs que le commerçant a retapés. La photo n'est pas gardée par l'API.

#### Avec le modèle précis
La lecture prend 2 à 3 minutes. La réponse est **202**, sans page :
```json
{ "lecture": "q3Zk...", "etat": "en_attente", "page": null, "conseils": [], "erreur": null }
```
Demander `GET /cahiers/{id}/lectures/{lecture}` toutes les 5 secondes, jusqu'à :
- `terminee` : ouvrir `/pages/{page}`. La page reste en attente, même si l'application a été fermée entre-temps.
- `echouee` : `erreur` donne la raison, au format habituel. La photo peut être renvoyée.

Une photo à la fois par cahier, cinq au plus pour tout le serveur : sinon 503 `SERVER_BUSY`. Après un redémarrage de l'API, `READING_NOT_FOUND` : renvoyer la photo. **Page droite** : ce modèle ne redresse pas une page couchée.

Une application qui doit marcher partout gère les deux réponses, 201 et 202.

### Lire et corriger

| Route | Rôle |
|---|---|
| `GET …/ecritures?apres=0&limite=100` | Journal, par morceaux. `suivant` donne la suite |
| `POST …/ecritures/{n}/correction` | Annule la ligne et ajoute la bonne, avec un `motif` |
| `POST …/ecritures/{n}/annulation` | Retire la ligne des comptes, avec un `motif` |
| `GET …/dettes` | Ce que doit chaque client. Négatif : il a une avance |
| `GET …/export.csv` | Lignes actives, pour un tableur |

### Refus à prévoir

| Statut | Code | Que faire |
|---|---|---|
| 404 | `PAGE_NOT_FOUND` | Page jetée, ou d'un autre cahier |
| 409 | `PAGE_CHANGED` | Relire la page, la montrer de nouveau |
| 409 | `PAGE_ALREADY_VALIDATED` | Lire `/ecritures` |
| 422 | `VALIDATION_REFUSED` | Corriger ou accepter les constats cités. `deja_saisie` dans `raisons_page` : la page ressemble à des ventes déjà enregistrées |
| 400 | `NO_TEXT_FOUND` | Reprendre la photo, ou saisir à la main |
| 400 | `NOT_A_SALES_PAGE` | Presque aucun nombre lu. Reprendre la photo, ou saisir à la main |
| 400 | `TOO_MANY_LINES` | Une seule page par photo |
| | `READING_FAILED` | Dans `erreur` d'une lecture précise. Reprendre la photo, ou saisir à la main |
| 404 | `READING_NOT_FOUND` | Regarder les pages en attente, puis renvoyer la photo |
| 409 | `PHOTO_ALREADY_SENT` | Ouvrir la page donnée dans `page` |
| 422 | `IDEMPOTENCY_KEY_REUSED` | Prendre une nouvelle valeur pour cette action |

Tous les champs et tous les codes sont dans `/docs`.

---

## Parcours

Pour savoir où les gens s'arrêtent. **Demander d'abord l'accord de l'utilisateur**, puis envoyer `X-Suivi-Parcours: oui` et `X-Device-ID` avec chaque demande. Sans ces deux en-têtes, rien n'est gardé.

- `POST /parcours` : écrans ouverts, 50 au plus par envoi. Réponse : `{"gardes": 2}`.
- `DELETE /parcours` : l'utilisateur change d'avis, tout est effacé.

```json
{"ecrans": [{"ecran": "ecran_accueil", "il_y_a_s": 60, "duree_ms": 4000}, {"ecran": "ecran_saisie"}]}
```

Écrans possibles : `ecran_accueil`, `ecran_creation`, `ecran_code_secours`, `ecran_saisie`, `ecran_photo`, `ecran_controle`, `ecran_validation`, `ecran_dettes`, `ecran_journal`, `ecran_preuve_de_vie`, `camera_refusee`, `sortie`.

L'API note elle-même ce qu'elle voit (page saisie, page validée…). Détails : [parcours/README.md](../../parcours/README.md).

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
| Images guidées par minute | 240, et 600 par adresse | `/face/guide` seulement, comptées à part |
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