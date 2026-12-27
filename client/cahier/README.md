<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Dimanche 27 Décembre 2026 11:10
 * @ Description: Rôle, inventaire et décisions de la page du cahier
 */
-->

# client/cahier

**Rôle** : tenir son cahier depuis un téléphone, sans rien installer.

Lancer l'API, puis ouvrir http://localhost:8000/application/. Depuis un autre appareil, il faut une adresse en HTTPS : sinon la clé passe en clair sur le réseau.

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `index.html`, `style.css` | Structure et apparence, claire ou sombre | Ibra Le Jorgo | 27/12/2026 |
| `principal.js` | Choix de l'écran, ouverture, code de secours, réglages | Ibra Le Jorgo | 27/12/2026 |
| `pages.js` | Photographier, écrire, vérifier, valider une page | Ibra Le Jorgo | 27/12/2026 |
| `lignes.js` | Carte d'une ligne, défauts en mots simples | Ibra Le Jorgo | 27/12/2026 |
| `comptes.js` | Dettes, journal, corrections, téléchargement | Ibra Le Jorgo | 27/12/2026 |
| `api.js` | Appels à l'API, nouveaux essais sans doublon | Ibra Le Jorgo | 27/12/2026 |
| `outils.js` | Construction des écrans, sommes, messages | Ibra Le Jorgo | 27/12/2026 |

## Décisions
Voir D-061. En plus :
- Les textes passent par `h()`, jamais par `innerHTML` : un nom de client ne peut pas devenir du code. Un test le vérifie.
- La photo reste affichée seulement pendant la correction. Elle n'est gardée nulle part.
- L'API seule vérifie les calculs. La page affiche ce qu'elle répond.

## Limites
- Sans réseau, rien ne s'enregistre. Une page en cours de saisie est perdue si on ferme l'onglet avant « Vérifier ».
- Essayée dans Chromium avec un écran de 360 px, pas encore sur de vrais téléphones ni avec de vrais commerçants.

## Historique
- **27/12/2026** : création (T-15). Essai complet : [tests/navigateur](../../tests/navigateur/README.md).
