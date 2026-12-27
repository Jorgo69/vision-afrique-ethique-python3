<!--
@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:36
@ Description: Suivi du parcours
-->

# parcours

Savoir où les gens s'arrêtent, sans savoir ce qu'ils vendent (D-037, D-058).

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `evenements.py` | Liste fermée des étapes, et routes qui y correspondent | Ibra Le Jorgo | 27/12/2026 |
| `stockage.py` | Garde les étapes, les efface après `PARCOURS_JOURS` (90) | Ibra Le Jorgo | 27/12/2026 |
| `observateur.py` | Note les étapes que l'API voit, une fois la réponse partie | Ibra Le Jorgo | 27/12/2026 |
| `rapport.py` | Où les gens s'arrêtent | Ibra Le Jorgo | 27/12/2026 |

## Lire le rapport

```bash
python -m parcours.rapport
```

Sur le serveur seulement : aucune route ne le donne. Une visite se termine après 30 minutes sans rien faire.

## Ce qui est gardé

Un repère d'appareil, l'étape, le résultat, la minute et la durée. Rien d'autre, et seulement si la demande porte `X-Suivi-Parcours: oui`.

Le repère n'est pas celui des écritures du cahier. Mais qui possède à la fois la base et `VISION_SECRET_PART1` peut refaire le lien. Avec très peu d'utilisateurs, l'heure seule peut aussi suffire à deviner.

## Ajouter une étape

Dans `EtapeApi` et `ROUTES` si l'API la voit, dans `Ecran` si seule l'application la connaît.
