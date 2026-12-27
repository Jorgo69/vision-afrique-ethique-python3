<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 14:01
 * @ Description: Rôle et inventaire du module cahier
 */
-->

# cahier

**Rôle** : transformer la photo d'un cahier de ventes en lignes vérifiables.

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `domaine/` | Règles métier, sans dépendance extérieure | Ibra Le Jorgo | 26/12/2026 |
| `service.py` | Enchaîne domaine et stockage : valider, corriger, annuler, dettes | Ibra Le Jorgo | 27/12/2026 |
| `export.py` | CSV pour tableur, formules neutralisées | Ibra Le Jorgo | 27/12/2026 |
| `lecture/` | Photo vers page proposée | Ibra Le Jorgo | 27/12/2026 |
| `stockage/` | Base SQLite, en ajout seul | Ibra Le Jorgo | 27/12/2026 |

**Historique** : 26/12/2026, création du domaine (T-03). 27/12/2026, enregistrement (T-05).

**Logique métier** : `docs/metier/cahier.md`.
