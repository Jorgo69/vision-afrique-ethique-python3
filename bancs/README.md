<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 15:53
 * @ Description: Rôle et inventaire des bancs d'essai
 */
-->

# bancs

**Rôle** : essais qui servent à choisir un outil. Rien ici n'est utilisé par l'API ni copié dans l'image Docker.

| Dossier | Rôle | Auteur | Date |
|---|---|---|---|
| `ocr/` | Comparer les OCR libres sur des pages de cahier (T-02) | Ibra Le Jorgo | 26/12/2026 |
| `visage/` | Comparer les modèles libres de reconnaissance (T-13) | Ibra Le Jorgo | 26/12/2026 |
| `vivant/` | Mesurer la preuve de vie sur de vraies personnes et de vraies attaques (T-14) | Ibra Le Jorgo | 27/12/2026 |

**Historique** : 26/12/2026, création pour T-02, puis ajout de `visage/` pour T-13.

**Décision** : un banc a son propre environnement Python s'il demande des outils en plus. `visage/` utilise celui de l'API avec `requirements-dev.txt`.
