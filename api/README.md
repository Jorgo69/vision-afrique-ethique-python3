<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 23:16
 * @ Description: Inventaire du dossier api
 */
-->

# api

**Rôle** : ce que l'API montre à l'extérieur, routes et présentation.

| Élément | Rôle | Auteur | Date |
|---|---|---|---|
| `description.py` | Texte affiché en tête de la documentation | Ibra Le Jorgo | 26/12/2026 |
| `application.py` | Sert la page du cahier avec ses protections | Ibra Le Jorgo | 27/12/2026 |
| `dependances.py` | Vérifications communes aux routes : place dans la file, clé du cahier, débit | Ibra Le Jorgo | 26/12/2026 |
| `modeles_cahier.py` | Entrées et sorties : ouverture d'un cahier | Ibra Le Jorgo | 27/12/2026 |
| `modeles_page.py` | Entrées et sorties : pages, écritures, dettes | Ibra Le Jorgo | 27/12/2026 |
| `conversion_cahier.py` | Passe des modèles de l'API à ceux du domaine, et retour | Ibra Le Jorgo | 27/12/2026 |
| `ecriture_cahier.py` | Vérifie la clé et agit une seule fois, dans la même transaction | Ibra Le Jorgo | 27/12/2026 |
| `erreurs_cahier.py` | Refus du cahier vers codes HTTP | Ibra Le Jorgo | 27/12/2026 |
| `erreurs_saisie.py` | Refus 422 sans répéter le contenu envoyé | Ibra Le Jorgo | 27/12/2026 |
| `endpoints/` | Routes | Ibra Le Jorgo | 11/2025 |
| `tests/` | Anciens essais manuels, hors de la suite de tests | Ibra Le Jorgo | 11/2025 |

**Historique** : 26/12/2026, texte de présentation sorti de `app.py`, qui approchait 300 lignes (T-12).
