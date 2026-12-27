<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Dimanche 27 Décembre 2026 10:16
 * @ Description: Enregistrement du cahier
 */
-->

# cahier/stockage

**Rôle** : garder les cahiers dans un fichier SQLite, en ajout seul (M-06, F-03).

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `base.py` | Connexion, transactions, création des tables au démarrage | Ibra Le Jorgo | 27/12/2026 |
| `tables.py` | Description des tables | Ibra Le Jorgo | 27/12/2026 |
| `conversion.py` | Écriture vers JSON et retour, sans perte | Ibra Le Jorgo | 27/12/2026 |
| `journal.py` | Relit, vérifie et prolonge un journal | Ibra Le Jorgo | 27/12/2026 |
| `acces.py` | Clé d'accès, code de secours, suppression | Ibra Le Jorgo | 27/12/2026 |
| `idempotence.py` | Une demande renvoyée donne la même réponse, sans refaire l'action | Ibra Le Jorgo | 27/12/2026 |
| `pages.py` | Pages en attente de validation, avec leur version | Ibra Le Jorgo | 27/12/2026 |
| `photos.py` | Photo déjà envoyée (F-01) | Ibra Le Jorgo | 27/12/2026 |

## Ce qui protège une écriture
1. **La base refuse** : modifier, effacer, ou insérer ailleurs qu'à la fin. Seul un cahier entier peut être supprimé.
2. **Chaque écriture porte l'empreinte de la précédente**, et le cahier porte un sceau qui dit où son journal s'arrête. Quelqu'un qui retire les blocages est donc repéré à la lecture suivante.
3. **Le domaine rejoue toutes les règles** à chaque lecture. 20 000 lignes : 1,3 s.

**Ce qui n'est pas détecté** : remplacer le fichier entier par une ancienne copie. Et quelqu'un qui a aussi `VISION_SECRET_PART1` peut tout refaire.

## À ne pas oublier
- **`VISION_SECRET_PART1` ne doit plus changer** une fois des cahiers créés : tous leurs journaux seraient signalés comme falsifiés.
- **Changer une règle du domaine** peut rendre illisibles d'anciennes écritures, car elles sont revérifiées. Augmenter alors `VERSION` dans `conversion.py`, et garder l'ancienne règle pour l'ancienne version.
- **Une seule API à la fois** sur ce fichier.

## Sauvegarder
Copier le fichier pendant que l'API tourne peut donner une copie abîmée. Cette commande donne une copie saine :
```bash
venv/bin/python -c "import sqlite3; sqlite3.connect('donnees/cahiers.db').execute(\"VACUUM INTO 'copie.db'\")"
```
La copie contient des noms et des dettes : la garder en lieu sûr, avec `VISION_SECRET_PART1` ailleurs.

**Historique** : 27/12/2026, création (T-05 phase 1).

**Décisions** : D-041, D-055.
