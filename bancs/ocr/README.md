<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 15:53
 * @ Description: Mode d'emploi du banc OCR
 */
-->

# bancs/ocr

**Rôle** : mesurer quel OCR libre lit le mieux les montants d'un cahier (T-02, D-007, D-028).

## Installer, une seule fois
```bash
python3 -m venv bancs/ocr/venv
bancs/ocr/venv/bin/python -m pip install -r bancs/ocr/requirements.txt
bancs/ocr/venv/bin/python -m bancs.ocr.preparer
```
Prévoir environ 650 Mo de disque. Internet ne sert qu'à l'installation : aucune photo ne quitte le PC.

## Ajouter une vraie page
1. Mettre la photo dans `donnees-privees/cahiers/`, avec un nom neutre : `page01.jpg`. Ce nom est affiché dans les résultats, donc pas de nom de client. Formats : jpg, png, webp.
2. Créer à côté `page01.txt` : recopier la page **exactement**, une ligne par ligne du cahier, fautes comprises. Ne rien corriger ni calculer.

```text
Awa 3 savon 1 500 reste 500
Koffi 2 riz 30 000
```
`donnees-privees/` est ignoré par git : ni les photos ni les textes ne partent sur GitHub.

Varier les pages : plusieurs écritures, stylos et éclairages, y compris des photos ratées.

## Comparer
```bash
bancs/ocr/venv/bin/python -m bancs.ocr.comparer --detail
bancs/ocr/venv/bin/python -m bancs.ocr.comparer donnees-privees/artificielles   # vérifier l'outil
bancs/ocr/venv/bin/python -m bancs.ocr.comparer --sans-relire                   # renoter sans relire
bancs/ocr/venv/bin/python -m bancs.ocr.comparer --moteur ppocr-v6-moyen         # moteur lent
```

## Modèles qui lisent une page entière
Mieux pour l'écriture à la main, mais lourds : aucun n'est branché dans l'API (D-064).
```bash
bancs/ocr/venv/bin/python -m bancs.ocr.preparer_vlm lighton          # un modèle, 1,1 Go. Sans nom : les cinq, 8 Go
bancs/ocr/venv/bin/python -m bancs.ocr.comparer --moteur lighton-ocr-2
```
`BANC_COTE=1600` lit une photo plus grande : un peu moins d'erreurs, deux fois plus de temps.

## Lire le tableau
| Colonne | Sens |
|---|---|
| Montants exacts | Part des montants d'au moins 100 F retrouvés au franc près |
| Après correction | La même part, une fois `s00` relu 500 et `oo0` relu 000 |
| Inventés après correction | Montants lus qui ne sont pas sur la page. Le plus dangereux |
| Erreurs de caractères | Part du texte mal lue, après correction |

**Limites** : la position n'est pas vérifiée, un bon montant sur la mauvaise ligne compte comme lu. Les quantités et les montants sous 100 F ne comptent pas dans le taux.

## Inventaire
| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `preparer.py` | Télécharge les modèles, fabrique 6 pages artificielles | Ibra Le Jorgo | 26/12/2026 |
| `lire.py` | Fait lire les pages à un moteur, mesure temps et mémoire | Ibra Le Jorgo | 26/12/2026 |
| `vlm.py` | Cinq modèles de page entière, avec llama.cpp sur ce PC | Ibra Le Jorgo | 01/01/2027 |
| `preparer_vlm.py` | Les télécharge et les vérifie | Ibra Le Jorgo | 01/01/2027 |
| `comparer.py` | Lance les moteurs et affiche le tableau | Ibra Le Jorgo | 26/12/2026 |
| `mesures.py` | Calcule les taux | Ibra Le Jorgo | 26/12/2026 |
| `chiffres.py` | Obsolète ici : déplacé dans `cahier/lecture/` le 27/12/2026, l'API s'en sert | Ibra Le Jorgo | 26/12/2026 |
| `requirements.txt` | Versions figées | Ibra Le Jorgo | 26/12/2026 |

**Historique** : 26/12/2026, création, outil vérifié sur pages artificielles. 01/01/2027, cinq modèles de page entière essayés sur de vraies écritures.

**Décisions** : D-028, D-029, D-030 et D-064 dans `DECISIONS.md`.
