<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Dimanche 27 Décembre 2026 11:10
 * @ Description: Essai de la page du cahier dans un vrai navigateur
 */
-->

# tests/navigateur

**Rôle** : suivre le parcours d'un commerçant dans Chromium, de la création à la suppression du cahier.

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `cahier.mjs` | Création, saisie, coupure de réseau, correction, photo, code de secours, suppression | Ibra Le Jorgo | 27/12/2026 |
| `preuve-de-vie.mjs` | Enregistrement, reconnaissance, carte fictive, arrêt de la caméra | Ibra Le Jorgo | 01/01/2027 |
| `preuve-de-vie-arret.mjs` | Arrêt avant la fin du défi, mouvement limité dans le temps et confirmé | Ibra Le Jorgo | 01/01/2027 |

## Lancer
Il faut Node et `playwright-core` (Apache-2.0, gratuit), installés **hors du projet** :
```bash
npm install --prefix ~/outils-navigateur playwright-core
npx --prefix ~/outils-navigateur playwright-core install chromium-headless-shell

# API temporaire : le parcours va plus vite qu'une personne, d'où les limites relevées
ENVIRONMENT=development DEBIT_PAR_MINUTE=300 DEBIT_PAR_MINUTE_ADRESSE=600 BASE_DONNEES=/tmp/essai/cahiers.db \
  venv/bin/python -m uvicorn app:app --port 8011 --no-proxy-headers

BASE_URL=http://localhost:8011 NODE_PATH=~/outils-navigateur/node_modules \
  CHROMIUM=<chemin de chrome-headless-shell> PHOTO=tests/fixtures/page_cahier.jpg \
  node tests/navigateur/cahier.mjs
```
`VUES=<dossier>` ajoute une image de chaque écran, en clair et en sombre.

## Historique
- **27/12/2026** : création (T-15). Une case illisible plantait l'écran : trouvé ici, corrigé.
- **01/01/2027** : `preuve-de-vie.mjs` (T-22). Lancer `bancs.vivant.capturer`, puis donner dans `CAMERA` une vidéo `.mjpeg` en boucle d'une tête de face, à gauche, de face, à droite. Aucune n'est fournie : ce serait le visage de quelqu'un.
- **01/01/2027** : `preuve-de-vie-arret.mjs` (T-28). Même lancement, sans `CAMERA` : les avis de l'API sont simulés.
