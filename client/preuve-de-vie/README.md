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
venv/bin/python -m bancs.vivant.capturer   # puis http://localhost:8020 sur ce PC
```
Une seule page, sans bibliothèque. Elle affiche le mouvement, prend la photo quand la tête ne bouge plus, puis envoie les quatre photos à l'API. L'aperçu est en miroir, les photos envoyées ne le sont pas.

**Vie privée** : sans la case d'accord, rien n'est gardé. Avec, les photos restent dans `donnees-privees/vivant/`, sous un code (`p01`), jamais un nom. Protocole complet dans [bancs/vivant](../../bancs/vivant/README.md).

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `index.html` | Caméra, mouvements, résultat, accord | Ibra Le Jorgo | 27/12/2026 |

**Historique** : 27/12/2026, création. Essayée dans Chromium avec une fausse caméra : parcours réussi en 6 secondes, photo plate refusée, caméra refusée expliquée. **Pas encore essayée par une vraie personne.**
