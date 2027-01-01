<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Dimanche 27 Décembre 2026 10:08
 * @ Description: Protocole et résultats de la mesure de la preuve de vie
 */
-->

# bancs/vivant

**Rôle** : compter combien d'attaques passent, et combien de vraies personnes sont refusées (T-14, D-051).

## Protocole
Sans caméra sur le PC, ajouter `--telephone` à la commande de l'étape 2, puis lire le code QR avec un téléphone du même Wi-Fi.

1. **Accord écrit** de chaque personne : à quoi servent ses photos, où elles sont, comment les faire effacer.
2. `ENVIRONMENT=development venv/bin/python -m bancs.vivant.capturer`, puis http://localhost:8020. Ouvrir « Garder les photos », cocher l'accord, choisir un code par personne (`p01`, `p02`) et le type d'essai.
3. **Vraie personne d'abord** : son premier essai réussi l'enregistre, les suivants sont comparés à lui.
4. **Attaques** : garder le code de la personne imitée. Suivre les consignes en inclinant la photo, en l'approchant, en la courbant. Chercher vraiment à tromper le système.
5. Garder **tous** les essais, ratés compris. En jeter fausserait la mesure.

| Type | Essais à faire | Barre (D-051) |
|---|---|---|
| Vraie personne | 60 au moins, 10 personnes ou plus | 10 % de refus au plus |
| Photo imprimée | 60, papier mat et brillant, plusieurs tailles | 0 acceptée |
| Photo sur un écran | 60, téléphone et ordinateur | 0 acceptée |
| Vidéo sur un écran | 20 ou plus | Aucune : elle peut passer |

```bash
venv/bin/python -m bancs.vivant.rejouer                 # taux, marges et raisons des refus
venv/bin/python -m bancs.vivant.rejouer --effacer p01   # effacer tout ce qui concerne une personne
```

## Résultats
**Aucun pour l'instant.** Il faut de vraies personnes et de vraies attaques.

0 erreur sur 60 veut dire « moins de 6 % environ », pas « impossible ». Les laboratoires font 150 essais par type.

## Inventaire
| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `capturer.py` | Sert la page sur ce PC, avec l'API | Ibra Le Jorgo | 27/12/2026 |
| `telephone.py` | Adresse, certificat, code QR et code secret pour un téléphone | Ibra Le Jorgo | 01/01/2027 |
| `captures.py` | Garde, relit et efface les essais | Ibra Le Jorgo | 27/12/2026 |
| `rejouer.py` | Rejoue les essais avec le code de l'API | Ibra Le Jorgo | 27/12/2026 |
| `mesures.py` | Taux, marges et barres | Ibra Le Jorgo | 27/12/2026 |

**Historique** : 27/12/2026, création. 01/01/2027, essai possible avec un téléphone (T-21, D-069).

**Décision** : MiniFASNet n'est pas branché. Il ne le sera que si les barres ne sont pas tenues, car l'origine de ses photos d'entraînement est inconnue (D-050, D-054).
