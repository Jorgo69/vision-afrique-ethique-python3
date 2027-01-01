<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 13:01
 * @ Description: Inventaire des routes HTTP
 */
-->

# api/endpoints

**Rôle** : routes HTTP : validation des entrées et traduction des erreurs.

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `face.py` | `/face/tokenize`, `/face/match` | Ibra Le Jorgo | 11/2025, modifié le 27/12/2026 |
| `vivant.py` | `/face/defis`, `/face/enregistrer`, `/face/verifier` | Ibra Le Jorgo | 27/12/2026 |
| `identite.py` | `/identite/verifier` : pièce, portrait et personne présente | Ibra Le Jorgo | 01/01/2027 |
| `appareil.py` | `/appareils` | Ibra Le Jorgo | 26/12/2026 |
| `cahiers.py` | `/cahiers` : créer, changer la clé, récupérer, supprimer | Ibra Le Jorgo | 27/12/2026 |
| `pages.py` | `/cahiers/{id}/…` : pages, écritures, dettes, export | Ibra Le Jorgo | 27/12/2026 |
| `photos.py` | `/cahiers/{id}/photos` : lit une page | Ibra Le Jorgo | 27/12/2026 |
| `parcours.py` | `/parcours` : écrans signalés, effacement | Ibra Le Jorgo | 27/12/2026 |

**Historique** : 26/12/2026, typage strict, cause d'origine conservée dans chaque erreur. Erreurs d'analyse regroupées dans `analyser_image` (T-07). Numéro d'appareil (T-12). 27/12/2026, `/face/extract`, âge et genre retirés (T-13). Routes avec preuve de vie (T-14).

**Décisions** : D-005, D-032, D-038 et D-043 dans `DECISIONS.md`.
