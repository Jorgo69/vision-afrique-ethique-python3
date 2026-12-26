<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 14:01
 * @ Description: Inventaire des tests du cahier
 */
-->

# tests/cahier

**Rôle** : tests du module cahier, sans modèle ni réseau.

```bash
venv/bin/python -m pytest tests/cahier
```

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `conftest.py` | Réglage de Hypothesis | Ibra Le Jorgo | 26/12/2026 |
| `test_montant.py` | Montants | Ibra Le Jorgo | 26/12/2026 |
| `test_quantite.py` | Quantités et produits | Ibra Le Jorgo | 26/12/2026 |
| `strategies.py` | Fabrique de ventes justes ou quelconques | Ibra Le Jorgo | 26/12/2026 |
| `test_ligne.py` | Construction des lignes | Ibra Le Jorgo | 26/12/2026 |
| `test_coherence.py` | Chaque règle, et comparaison avec un calcul indépendant | Ibra Le Jorgo | 26/12/2026 |
| `test_suggestion.py` | Suggestions justes, et silence dans le doute | Ibra Le Jorgo | 26/12/2026 |
| `test_isolement.py` | Aucun import extérieur dans le domaine | Ibra Le Jorgo | 26/12/2026 |
| `test_contre_exemples.py` | CrossHair sur les contrats, et détection d'un bug volontaire | Ibra Le Jorgo | 26/12/2026 |

**Historique** : 26/12/2026, création (T-03, phase 1), puis lignes, cohérence et suggestions (phase 2).
