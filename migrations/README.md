<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Dimanche 27 Décembre 2026 10:16
 * @ Description: Versions des tables
 */
-->

# migrations

**Rôle** : créer les tables et les faire évoluer sans perdre de données, avec Alembic. Joué tout seul au démarrage de l'API.

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `env.py` | Relie Alembic à la base de l'API | Ibra Le Jorgo | 27/12/2026 |
| `versions/0001_journal.py` | Cahiers, écritures et leurs blocages | Ibra Le Jorgo | 27/12/2026 |
| `versions/0002_acces.py` | Clés, codes de secours, réponses déjà données | Ibra Le Jorgo | 27/12/2026 |
| `versions/0003_pages.py` | Pages en attente | Ibra Le Jorgo | 27/12/2026 |
| `versions/0004_parcours.py` | Étapes du parcours | Ibra Le Jorgo | 27/12/2026 |
| `versions/0005_photos.py` | Photos reçues et texte lu | Ibra Le Jorgo | 27/12/2026 |
| `versions/0006_secours.py` | Recherche d'un cahier par son code de secours | Ibra Le Jorgo | 27/12/2026 |

**Règle** : ne jamais modifier une version déjà utilisée, en ajouter une.

**Historique** : 27/12/2026, création (T-05).
