<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 11:45
 * @ Description: Logique métier du module cahier
 */
-->

# Module cahier : logique métier

**Statut** : proposition du 26/12/2026, à valider avec de vrais commerçants.

## Principe
Le système **propose**, le commerçant **valide**. Une valeur illisible est signalée, jamais devinée en silence.

## Parcours
1. Le commerçant envoie la photo d'une page.
2. Le système contrôle la qualité (flou, lumière, page coupée) et demande une autre photo si besoin.
3. L'OCR lit, les règles transforment le texte en lignes : date, client, article, quantité, prix, total, payé, reste.
4. Chaque ligne est `cohérente` ou `à vérifier`, avec la raison.
5. Le commerçant corrige et valide. Ses corrections enrichissent son propre lexique.
6. Les lignes validées deviennent des ventes, dettes ou paiements exportables.

## Règles
| N° | Règle |
|---|---|
| M-01 | Montants en francs CFA entiers. Aucun nombre à virgule flottante. |
| M-02 | quantité × prix unitaire = total, sinon `à vérifier`. |
| M-03 | payé + reste = total, sinon `à vérifier`. |
| M-04 | Somme des lignes = total de page, s'il est écrit. |
| M-05 | Une correction calculée est une suggestion visible, jamais appliquée seule. |
| M-06 | Une ligne validée ne se modifie pas : on ajoute une ligne de correction. |
| M-07 | Date absente, future ou incohérente : `à vérifier`. |
| M-08 | Rien n'entre dans les comptes sans validation humaine. |

### Règles ajoutées avec le plan T-03 (validées le 26/12/2026, voir D-017)
| N° | Règle | Exemple |
|---|---|---|
| M-09 | Une ligne incohérente peut être validée si le commerçant accepte chaque raison. L'acceptation est conservée. | Rabais : 2 × 15 000 vendu 28 000 |
| M-10 | Les quantités peuvent être décimales, jusqu'au millième. Un produit non entier est `à vérifier`, jamais arrondi. | 2,5 kg × 333 F = 832,5 F |
| M-11 | Un remboursement de dette est une ligne à part, pas une vente. | « Awa a payé 5 000 » |
| M-12 | Si ni payé ni reste ne sont écrits, « tout payé » est suggéré, puis confirmé par le commerçant. | « Riz 30 000 », sans autre mention |

## Fraude et attaques
| N° | Scénario | Réponse prévue |
|---|---|---|
| F-01 | Même photo envoyée deux fois | Empreinte du fichier, refus |
| F-02 | Même page rephotographiée | Comparaison d'image et de contenu, alerte |
| F-03 | Montant modifié après validation | Historique non modifiable (M-06) |
| F-04 | Vente antidatée | Date écrite et date d'envoi conservées toutes les deux |
| F-05 | Texte piégé dans le cahier (SQL, HTML, formule de tableur) | Traité comme du texte, neutralisé à l'export |
| F-06 | Fichier piégé (image géante, faux type) | Contrôle du contenu réel et des dimensions avant décodage |
| F-07 | Accès au cahier d'un autre commerçant | Contrôle du propriétaire à chaque requête |
| F-08 | Envois massifs | Limite de débit et de taille |

## Vie privée
- Les noms des clients endettés sont des données personnelles.
- La photo est supprimée après validation, sauf choix explicite du commerçant.
- Aucun nom ni montant dans les journaux techniques.
- Photos de test : accord du commerçant et noms masqués.

## Questions ouvertes
- Quelles colonnes les commerçants écrivent-ils vraiment ?
- Quelles abréviations et langues locales apparaissent ?
- Qui utilise le résultat : le commerçant, son comptable, une appli de gestion ?
