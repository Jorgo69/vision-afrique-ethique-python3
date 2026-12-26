<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 13:01
 * @ Description: Inventaire du dossier services
 */
-->

# services

**Rôle** : logique d'analyse d'image, indépendante du HTTP.

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `face_extractor.py` | Chargement du modèle et analyse d'un visage | Ibra Le Jorgo | 11/2025 |
| `execution.py` | Calculs lourds hors de la boucle d'événements | Ibra Le Jorgo | 26/12/2026 |
| `face_extractor copy.py` | Ancienne copie, conservée, hors vérifications | Ibra Le Jorgo | 11/2025 |

**Historique** : 26/12/2026, typage strict. insightface n'étant pas typé, `Visage` et `ModeleVisage` fixent ce qu'on en attend.

**Décisions** : D-005 dans `DECISIONS.md`.
