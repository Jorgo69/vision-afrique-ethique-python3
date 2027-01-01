<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 15:53
 * @ Description: Inventaire des tests des bancs
 */
-->

# tests/bancs

**Rôle** : vérifier que les bancs d'essai comptent juste. Aucun OCR ni modèle de visage n'est lancé ici.

```bash
venv/bin/python -m pytest tests/bancs
```

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `test_mesures.py` | Lecture des nombres, taux, remise en lignes | Ibra Le Jorgo | 26/12/2026 |
| `test_chiffres.py` | Correction des chiffres, sans toucher aux mots | Ibra Le Jorgo | 26/12/2026 |
| `test_visage.py` | Taux d'erreur, seuil, marge | Ibra Le Jorgo | 26/12/2026 |
| `test_telephone.py` | Page ouverte à un téléphone : code, certificat, code QR | Ibra Le Jorgo | 01/01/2027 |

**Historique** : 26/12/2026, création (T-02), puis `test_visage.py` (T-13).

**Décision** : `preparer.py`, `lire.py` et `comparer.py` ne sont pas couverts ici, car ils demandent les modèles. Ils sont vérifiés en lançant le banc sur les pages artificielles.
