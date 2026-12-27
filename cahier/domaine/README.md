<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 14:01
 * @ Description: Inventaire et principes du domaine
 */
-->

# cahier/domaine

**Rôle** : dire ce qui est juste, à vérifier ou validé dans un cahier.

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `montant.py` | Francs CFA entiers (M-01) | Ibra Le Jorgo | 26/12/2026 |
| `quantite.py` | Quantités en millièmes et produit par un prix (M-10) | Ibra Le Jorgo | 26/12/2026 |
| `ligne.py` | Ventes et remboursements, champs absents ou illisibles (M-11) | Ibra Le Jorgo | 26/12/2026 |
| `coherence.py` | Toutes les raisons de vérifier une ligne (M-02, M-03, M-07, M-10, M-12, M-13) | Ibra Le Jorgo | 26/12/2026 |
| `suggestion.py` | Valeurs proposées, jamais appliquées (M-05, M-12) | Ibra Le Jorgo | 26/12/2026 |
| `page.py` | Total de page (M-04) | Ibra Le Jorgo | 26/12/2026 |
| `validation.py` | Décision humaine sur une ligne ou une page (M-08, M-09) | Ibra Le Jorgo | 26/12/2026 |
| `journal.py` | Écritures en ajout seul, corrections et dettes (M-06) | Ibra Le Jorgo | 26/12/2026 |
| `doublon.py` | Page déjà dans les comptes (F-02) | Ibra Le Jorgo | 27/12/2026 |
| `noms.py` | Client connu à une lettre près | Ibra Le Jorgo | 27/12/2026 |

## Enchaînement
`ligne` → `coherence` et `suggestion` → `page` → `validation` → `journal`

## Principes
- Absent, illisible et zéro sont trois choses différentes.
- N'importer que la bibliothèque standard et le domaine : un test le vérifie.
- Un objet qui existe est valide : le contrôle est fait à la création.
- Ne jamais arrondir en silence.
- Les lignes `post:` des commentaires sont des contrats lus par CrossHair : les modifier change ce qui est vérifié.

**Historique** : 26/12/2026, montants et quantités (T-03, phase 1), puis lignes, cohérence et suggestions (phase 2), puis page, validation et journal (phase 3).

**Décisions** : D-005, D-015, D-016, D-018 à D-025.
