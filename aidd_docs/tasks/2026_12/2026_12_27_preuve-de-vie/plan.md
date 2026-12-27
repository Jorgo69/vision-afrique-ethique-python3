---
objective: "L'API refuse la photo d'une photo, imprimée ou sur un écran, avec un taux d'erreur mesuré sur de vraies attaques, et dit clairement ce qu'elle n'arrête pas."
status: in-progress
---

# Plan: T-14 Preuve de vie

## Overview

| Field      | Value |
| ---------- | ----- |
| **Goal**   | Demander à la personne de tourner la tête dans un ordre tiré au hasard, puis vérifier les photos |
| **Source** | `DECISIONS.md` (D-003, D-042), limites écrites dans `README.md` |

## Phases

| #   | Phase | File |
| --- | ----- | ---- |
| 1   | Le défi : ordres au hasard et sens de la tête | [`phase-1.md`](./phase-1.md) |
| 2   | Enregistrer et vérifier avec preuve de vie | [`phase-2.md`](./phase-2.md) |
| 3   | Page de capture et mesure sur de vraies attaques | [`phase-3.md`](./phase-3.md) |

## Resources

| Source | Verified |
| ------ | -------- |
| https://github.com/minivision-ai/Silent-Face-Anti-Spoofing | Modèle MiniFASNet qui repère papier et écran sur une seule photo. Code sous Apache-2.0. Rien n'est dit sur la licence des poids ni sur les photos d'entraînement. Ses auteurs préviennent que le résultat dépend de l'appareil et du lieu |
| https://github.com/facenox/face-antispoof-onnx | Même famille, Apache-2.0, 1,82 Mo, 98,2 % selon ses auteurs sur CelebA-Spoof. Photos d'entraînement non précisées. Masques non couverts |
| https://github.com/ZhangYuanhan-AI/CelebA-Spoof | Photos réservées à la recherche non commerciale : à ne pas utiliser ici |
| https://hyperverge.co/blog/iso-pad-level-3-meaning/ | La norme ISO/IEC 30107-3 compte à part les attaques acceptées, par type, et les vraies personnes refusées. Elle ne définit aucun niveau. Source secondaire, norme payante non lue |
| https://ibeta.com/wp-content/uploads/2025/03/250301-ETC-PAD-Level-1-Confirmation-Letter.pdf | Un laboratoire fait 150 essais par type d'attaque. Vu dans un résumé de recherche, lettre non lue en entier |
| https://arxiv.org/html/2512.10653v1 | Une fausse caméra peut envoyer des images fabriquées sans passer par l'objectif. Les défis seuls ne l'arrêtent pas |

## Decisions

| Decision | Why |
| -------- | --- |
| Défi de mouvement avec nos modèles actuels, YuNet et SFace | Rien à installer, aucune licence douteuse. Essai du 27/12/2026 sur 300 photos : une photo plate pivotée de 30 à 45 degrés déplace le nez de 0,05 en général, et de moins de 0,25 dans 99 % des cas. Les vraies têtes tournées dépassent 0,3 |
| Quelques photos, pas une vidéo | Moins de données pour l'utilisateur, et aucun décodeur vidéo à exposer aux fichiers piégés |
| Comparer toutes les photos entre elles et au token | Sinon une personne pourrait faire le défi et une photo d'une autre passer pour elle. Une tête tournée reste reconnue : 3 refus sur 160 paires, contre 7 sur 315 de face |
| Défi signé, valable 90 secondes, une seule fois | Empêche de rejouer une réponse. Rien n'est gardé, sauf les défis déjà utilisés, en mémoire, comme les compteurs de débit |
| Nouvelles routes, les anciennes restent | `/face/tokenize` et `/face/match` servent encore sans caméra, avec leur limite écrite |
| Preuve de vie aussi à l'enregistrement | Sinon on enregistre le visage de quelqu'un d'autre avec sa photo |
| MiniFASNet seulement s'il améliore la mesure de la phase 3 | Origine des poids inconnue, et il peut refuser de vraies personnes. À décider avec des chiffres |
| Ne jamais promettre plus que la mesure | Une vidéo de la personne, plusieurs photos d'elle sous différents angles, un masque ou une fausse caméra peuvent passer. L'API reçoit des fichiers : elle ne peut pas savoir s'ils viennent d'un vrai appareil photo |
