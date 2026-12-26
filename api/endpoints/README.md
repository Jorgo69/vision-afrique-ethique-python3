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
| `face.py` | `/face/extract`, `/face/tokenize`, `/face/match` | Ibra Le Jorgo | 11/2025, modifié le 26/12/2026 |
| `appareil.py` | `/appareils` | Ibra Le Jorgo | 26/12/2026 |

**Historique** : 26/12/2026, typage strict, cause d'origine conservée dans chaque erreur. Erreurs d'analyse regroupées dans `analyser_image` (T-07). Numéro d'appareil (T-12).

**Décisions** : D-005, D-032 et D-038 dans `DECISIONS.md`.
