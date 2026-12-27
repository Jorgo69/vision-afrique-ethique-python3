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

### Règle ajoutée pendant la phase 2 (confirmée le 26/12/2026)
| N° | Règle | Exemple |
|---|---|---|
| M-13 | Une dette ou un remboursement sans nom de client est `à vérifier`. Une vente entièrement payée n'a pas besoin de nom. | « Riz 30 000, reste 10 000 », mais qui doit ? |

### Règle ajoutée avec la lecture de photo (27/12/2026, voir D-059)
| N° | Règle | Exemple |
|---|---|---|
| M-14 | Chaque somme lue par la machine est `à vérifier`, même si la ligne est juste. L'accord est conservé. | « 45 000 » lu, mais peut-être 15 000 écrit |

### Précisions
- **Date (M-07)** : « incohérente » veut dire après le jour d'envoi, ou plus d'un an avant (D-019).
- **Total** : obligatoire pour une vente. Quantité, prix et article sont facultatifs, mais signalés s'ils sont illisibles.
- **Payé et reste** : si un seul des deux est écrit, l'autre est suggéré et la ligne reste `à vérifier`.

### Quand le système suggère, et quand il se tait (D-020)
| Situation | Suggestion |
|---|---|
| 2 × 15 000, total écrit 3 000 | Total 30 000 |
| Total illisible, calculable d'une seule façon | Ce total |
| Total sûr, prix ou quantité illisible | La valeur, si elle tombe juste |
| Rien sur le paiement | Tout payé (M-12) |
| 2 × 15 000, total 28 000, payé 28 000 | Aucune : c'est sans doute un rabais (M-09) |
| Produit et paiement donnent deux totaux différents | Aucune : impossible de savoir lequel est faux |
| Déjà payé plus que le total écrit | Aucune valeur tirée de ce total (E-007) |

### Ce que le commerçant peut accepter, ou doit corriger (D-022)
| Il peut accepter | Il doit corriger |
|---|---|
| Rabais, produit non entier | Total, payé, reste ou montant absent ou illisible |
| Date absente, future ou ancienne | Payé + reste différent du total |
| Nom, article, prix ou quantité manquant ou illisible | Rien d'écrit sur le paiement |
| Total de page faux | |

### Journal et dettes
- Corriger = annuler l'ancienne écriture avec un motif, puis ajouter la nouvelle. Les deux restent visibles.
- Dette = restes dus moins remboursements, sur les lignes actives. Négative si le client a une avance.
- « Awa » et « AWA » sont la même cliente. « Awa » et « Hawa » restent séparées (D-025).
- Les dettes sans nom sont regroupées à part.
- Le total de page compte les ventes, pas les remboursements (D-024).

## Fraude et attaques
| N° | Scénario | Réponse prévue |
|---|---|---|
| F-01 | Même photo envoyée deux fois | Empreinte du fichier, refus |
| F-02 | Même page rephotographiée | Comparaison du contenu, alerte à accepter (D-060) |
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
