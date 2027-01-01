<!--
@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 11:00
@ Description: Lecture d'une photo de cahier
-->

# cahier/lecture

De la photo à une page proposée, que le commerçant corrige et valide (T-04, D-059).

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `photo.py` | Enchaîne copie propre, lecture et conseil | Ibra Le Jorgo | 27/12/2026 |
| `moteur.py` | PP-OCRv6 petit, page remise droite | Ibra Le Jorgo | 27/12/2026 |
| `precise.py` | LightOn OCR 2, le choix « précis » | Ibra Le Jorgo | 01/01/2027 |
| `llama.py` | Lance llama.cpp le temps d'une lecture | Ibra Le Jorgo | 01/01/2027 |
| `attente.py` | File des lectures longues | Ibra Le Jorgo | 01/01/2027 |
| `lignes.py` | Remet les morceaux de texte en lignes | Ibra Le Jorgo | 27/12/2026 |
| `analyse.py` | Texte vers ventes, remboursements et total | Ibra Le Jorgo | 27/12/2026 |
| `nombres.py` | Découpe une ligne en mots, nombres et mots clés | Ibra Le Jorgo | 27/12/2026 |
| `dates.py` | Dates écrites en français | Ibra Le Jorgo | 27/12/2026 |
| `chiffres.py` | Lettres prises pour des chiffres | Ibra Le Jorgo | 26/12/2026 |

## Règles à garder
- Un nombre abîmé est `illisible`, jamais deviné. Un test le vérifie sur du texte quelconque.
- Chaque somme lue est à confirmer (M-14).
- « Awa savon 1 500 » ne crée pas de débiteur : le nom et l'article ne sont séparés que par une quantité.
- La photo n'est ni gardée, ni écrite dans les journaux.

## Changer de moteur
Écrire une classe avec la méthode `lire` de `Moteur`, puis la renvoyer dans `obtenir_moteur`. À faire si les vraies photos (T-02) en désignent un meilleur.
