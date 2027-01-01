<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Dimanche 27 Décembre 2026 10:08
 * @ Description: Mode d'emploi de la page de capture
 */
-->

# client/preuve-de-vie

**Rôle** : essayer la preuve de vie avec sa propre caméra, et récolter de quoi mesurer ses erreurs (T-14).

```bash
ENVIRONMENT=development venv/bin/python -m bancs.vivant.capturer   # puis http://localhost:8020 sur ce PC
ENVIRONMENT=development venv/bin/python -m bancs.vivant.capturer --telephone   # avec la caméra d'un téléphone
```
**Avec un téléphone** : le relier au même Wi-Fi, lire le code QR affiché, puis accepter l'avertissement du navigateur (« Paramètres avancés », « Continuer »). Il est normal : le certificat vient de ce PC. Ne pas montrer le code QR à d'autres.

Aucune bibliothèque. Un écran par étape. La caméra est jugée en direct, et chaque photo est prise quand la tête est bien placée et l'image nette (D-070). L'aperçu est en miroir, les photos envoyées ne le sont pas.

**Comparer avec sa carte d'identité** : choisir « Ma carte et mon visage », ajouter les deux côtés, puis suivre la voix. La page dit seulement si la carte correspond, et pourquoi. Elle n'affiche rien de ce qui est écrit dessus.

**Avec le téléphone d'une autre personne** : ajouter `--carte <fichier>` à la commande. La carte reste sur le PC, et le téléphone ne reçoit que la réponse.

**Vie privée** : la carte n'est jamais gardée. Sans la case d'accord, rien n'est gardé. Avec, les photos restent dans `donnees-privees/vivant/`, sous un code (`p01`), jamais un nom. Protocole complet dans [bancs/vivant](../../bancs/vivant/README.md).

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `index.html` | Structure des cinq écrans | Ibra Le Jorgo | 27/12/2026 |
| `style.css` | Apparence, claire ou sombre | Ibra Le Jorgo | 01/01/2027 |
| `principal.js` | Enchaînement des écrans et résultats | Ibra Le Jorgo | 01/01/2027 |
| `camera.js` | Guidage des mouvements et prise des photos | Ibra Le Jorgo | 01/01/2027 |
| `son.js` | Voix, sons et vibrations | Ibra Le Jorgo | 01/01/2027 |
| `api.js` | Appels à l'API et à l'outil | Ibra Le Jorgo | 01/01/2027 |

**Historique** : 27/12/2026, création. Essayée dans Chromium avec une fausse caméra : parcours réussi en 6 secondes, photo plate refusée, caméra refusée expliquée. **Pas encore essayée par une vraie personne.**

01/01/2027 : comparaison avec une carte d'identité (T-20).

01/01/2027 : essai avec un téléphone, photos lourdes réduites avant l'envoi (T-21).

01/01/2027 : essayée par une vraie personne sur deux téléphones, 3 réussites sur 15. Page refaite (T-22).

01/01/2027 : carte gardée sur le PC pendant un essai avec le téléphone d'un autre (T-24).

01/01/2027 : caméra avant ou arrière au choix (T-25, D-072).

01/01/2027 : arrêt automatique, mouvements limités à 20 secondes et confirmés par deux images (T-28, D-076).
