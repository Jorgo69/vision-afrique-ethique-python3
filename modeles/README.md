<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Dimanche 27 Décembre 2026 09:19
 * @ Description: Rôle du dossier des modèles
 */
-->

# modeles

**Rôle** : modèles de visage. Seul ce README est dans le dépôt.

```bash
venv/bin/python -m services.modeles
```

| Fichier | Rôle | Licence |
|---|---|---|
| `yunet.onnx` | Trouve les visages | MIT |
| `sface.onnx` | Calcule l'empreinte d'un visage | Apache-2.0 |
| `auraface.onnx` | Seulement pour comparer dans `bancs/visage` | Apache-2.0 |

**Historique** : 27/12/2026, création (T-13).

**Décision** : l'API vérifie ces fichiers à chaque démarrage et ne télécharge jamais rien elle-même.
