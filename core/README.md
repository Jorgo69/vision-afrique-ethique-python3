<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 13:01
 * @ Description: Inventaire du dossier core
 */
-->

# core

**Rôle** : configuration, schémas de réponse, erreurs et journalisation.

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `config.py` | Variables d'environnement, secret et clés contrôlés au démarrage | Ibra Le Jorgo | 11/2025 |
| `models.py` | Schémas Pydantic des réponses | Ibra Le Jorgo | 11/2025 |
| `errors.py` | Fabrique les réponses d'erreur | Ibra Le Jorgo | 11/2025 |
| `codes_erreur.py` | Liste des codes d'erreur | Ibra Le Jorgo | 27/12/2026 |
| `messages_erreur.py` | Message et conseil de chaque code | Ibra Le Jorgo | 27/12/2026 |
| `logger.py` | Journaux JSON avec numéro de demande | Ibra Le Jorgo | 11/2025, modifié le 26/12/2026 |
| `config copy.py, models copy.py` | Anciennes copies, conservées, hors vérifications | Ibra Le Jorgo | 11/2025 |

**Historique** : 26/12/2026, typage strict, `ConfigDict` à la place de `class Config`.

**Décisions** : D-005 et D-037 dans `DECISIONS.md`.
