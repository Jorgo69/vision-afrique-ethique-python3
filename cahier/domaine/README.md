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

## Principes
- N'importer que la bibliothèque standard et le domaine : un test le vérifie.
- Un objet qui existe est valide : le contrôle est fait à la création.
- Ne jamais arrondir en silence.
- Les lignes `post:` des commentaires sont des contrats lus par CrossHair : les modifier change ce qui est vérifié.

**Historique** : 26/12/2026, montants et quantités (T-03, phase 1).

**Décisions** : D-005, D-015, D-016.
