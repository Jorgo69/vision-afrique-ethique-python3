<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Dimanche 27 Décembre 2026 00:12
 * @ Description: Mode d'emploi et résultats du banc visage
 */
-->

# bancs/visage

**Rôle** : mesurer combien de fois un modèle libre se trompe de personne (T-13, D-044).

Demande `requirements-dev.txt`. Les modèles sont téléchargés dans `modeles/` au premier lancement (39 Mo pour SFace, 261 Mo pour AuraFace), puis vérifiés à chaque fois.

## Mesurer sur des photos publiques
Photos LFW : 13 000 photos de personnalités, 233 Mo.
```bash
mkdir -p donnees-privees/lfw && cd donnees-privees/lfw
curl -L https://ndownloader.figshare.com/files/5976015 -o lfw-funneled.tgz
echo "b47c8422c8cded889dc5a13418c4bc2abbda121092b3533a83306f90d900100a  lfw-funneled.tgz" | sha256sum -c && tar xzf lfw-funneled.tgz
cd ../..
venv/bin/python -m bancs.visage.comparer donnees-privees/lfw/lfw_funneled --moteur sface
```
**Pour la mesure seulement.** Les auteurs de LFW disent que ces photos ne suffisent pas à déclarer un outil bon pour un usage commercial, et que beaucoup d'origines y sont peu ou pas représentées.

## Mesurer sur des volontaires
1. Obtenir l'accord écrit de chaque personne : à quoi servent ses photos, où elles sont gardées, et qu'elle peut les faire effacer.
2. Un dossier par personne dans `donnees-privees/visages/`, avec un nom neutre : `p01`, `p02`. Le résultat n'affiche aucun nom.
3. 20 personnes et 5 photos chacune, prises à des jours, lumières et endroits différents.
4. Vérifier le seuil déjà choisi, sans en chercher un nouveau :
```bash
venv/bin/python -m bancs.visage.comparer donnees-privees/visages --moteur sface --photos 5 --seuil 0.40
```
`donnees-privees/` est ignoré par git et par Docker. 20 personnes donnent un premier avis, pas une preuve : le nombre de paires est trop petit pour vérifier 1 erreur sur 1 000.

## Résultats
Mesure du 26/12/2026 sur LFW, 2 photos par personne. Une photo sans visage trouvé compte comme un refus ; il n'y en a eu aucune.

**Les deux modèles sur les mêmes 840 personnes.** Le seuil est choisi sur une moitié, puis vérifié sur l'autre.

| | SFace | AuraFace |
|---|---|---|
| Seuil trouvé | 0,360 | 0,298 |
| Même personne refusée | 9 sur 420, 2,1 % (1,1 à 4,0 %) | 11 sur 420, 2,6 % (1,5 à 4,6 %) |
| Autre personne acceptée | 101 sur 87 990, 0,115 % | 73 sur 87 990, 0,083 % |
| Durée par photo | 30 ms | 511 ms |
| Mémoire | 226 Mo | 716 Mo |
| Taille | 39 Mo | 261 Mo |

Précision équivalente : les marges se recouvrent.

**SFace sur les 1 680 personnes qui ont au moins deux photos**, soit 1 680 paires d'une même personne et 1 410 360 paires de personnes différentes :

| Seuil | Même personne refusée | Autre personne acceptée |
|---|---|---|
| 0,363 | 20, 1,2 % | 1 359, 0,096 % : juste à la limite |
| **0,40** | **28, 1,7 % (1,2 à 2,4 %)** | **325, 0,023 %, environ 1 sur 4 300** |
| 0,45 | 59, 3,5 % | 28, 0,002 % |

Une même photo sert dans beaucoup de paires de personnes différentes. Ces paires ne sont donc pas indépendantes, et aucune marge n'est donnée pour ce taux. Sur quatre groupes séparés de 420 personnes, le seuil 0,40 donne 0,019 à 0,026 %.

**Visages africains : non mesurés.** Aucun chiffre ci-dessus ne vaut pour eux.

## Limites de qualité (D-047)
Mesurées le 27/12/2026 sur LFW, avec le seuil 0,40.

| Largeur du visage | Même personne refusée, sur 200 |
|---|---|
| 96 pixels, taille d'origine | 3 |
| **40** | **4** |
| 32 | 5 |
| 24 | 11, et 1 visage non trouvé |
| 18 | 30, et 10 visages non trouvés |

Deux photos floues d'inconnus se ressemblent : 0,2 % des inconnus sont acceptés avec un flou de 3 pixels sur un visage de 112, 0,8 % avec 4, 3,2 % avec 5. Avec des photos nettes : 0,02 %.

**Mesure remplacée le 01/01/2027 (D-074)** : elle refusait 30 à 35 % de photos nettes éclairées de côté. Nouvelle mesure, par zones de 16 pixels, limite 0,06 :

| | Avant | Après |
|---|---|---|
| Nettes, 362 personnes jamais vues pendant le réglage | 0 % | 0,3 % |
| Nettes, éclairées de côté (612 photos) | 30 à 35 % | 0 % |
| Petits visages nets, 55 pixels | 1,5 % | 0 % |
| Flou de 2 pixels | 69 % | 91 % |
| Flou de 3 pixels | 97 à 99 % | 100 % (99 % si sombre) |

Ancienne mesure, gardée pour mémoire :

| Netteté minimale 0,005 | Photos refusées |
|---|---|
| Nettes, 2 000 photos | 0,5 % |
| Flou de 2 pixels | 69 % (48 % si la photo est sombre) |
| Flou de 3 pixels | 98 % (91 % si sombre) |
| Flou de 4 pixels | 100 % (98 % si sombre) |

Première version écartée : sans lissage, une photo sombre et floue passait presque toujours, car l'arrondi des pixels et les blocs du JPEG passaient pour des détails.

## Sens de la tête (D-052)
```bash
venv/bin/python -m bancs.visage.pose donnees-privees/lfw/lfw_funneled
```
Mesure du 27/12/2026 : limites choisies sur 300 personnes, vérifiées sur 300 autres. Chaque photo est aussi inclinée comme une feuille, de 30 à 60 degrés, dans 4 directions.

| Limites | Vraies photos de face / entre deux / tournées | Photo plate lue comme tournée |
|---|---|---|
| 0,13 et 0,25, réglage | 65 / 25 / 11 % | 1,38 % |
| **0,13 et 0,30, réglage** | 65 / 28 / 8 % | 0,61 % |
| **0,13 et 0,30, vérification** | 69 / 26 / 6 % | **0,81 %**, 20 vues sur 2 457 |

Une photo sur 206 trompe des deux côtés. LFW ne donne pas l'angle réel des têtes : impossible d'en tirer le taux de vraies têtes tournées bien lues. La base Pointing'04, qui le donne, est hébergée derrière un certificat invalide.

## Inventaire
| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `moteurs.py` | SFace, avec le code de l'API, et AuraFace derrière la même fonction | Ibra Le Jorgo | 26/12/2026 |
| `mesures.py` | Ressemblances, seuil, taux et marges | Ibra Le Jorgo | 26/12/2026 |
| `comparer.py` | Lance la mesure sur un dossier de photos | Ibra Le Jorgo | 26/12/2026 |
| `pose.py` | Limites du sens de la tête, vraies photos et photos plates inclinées | Ibra Le Jorgo | 27/12/2026 |

**Historique** : 26/12/2026, création pour T-13. AuraFace mesuré sur la moitié des personnes, car il est environ 17 fois plus lent. 27/12/2026 : le banc utilise le code de l'API, et retrouve exactement les mêmes chiffres pour SFace à 0,40.

**Décision** : modèle et seuil retenus dans D-046.
