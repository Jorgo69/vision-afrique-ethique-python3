<!--
@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 16:18
@ Description: Brique de contrôle d'une pièce d'identité
-->

# identite

**Rôle** : lire une pièce d'identité et décider si elle est bien à la personne présente (T-17, D-065).

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `mrz.py` | Lignes codées de la norme OACI 9303 : champs et chiffres de contrôle | Ibra Le Jorgo | 01/01/2027 |
| `lecture.py` | De la photo aux lignes codées, même à l'envers ou couchée | Ibra Le Jorgo | 01/01/2027 |
| `decision.py` | Verdict et raisons | Ibra Le Jorgo | 01/01/2027 |

## S'en servir sans l'API
Aucun web ni base de données ici. Dans un autre projet Python :
```python
import datetime as dt
from identite.lecture import lire_piece

piece = lire_piece(open("carte.jpg", "rb").read(), dt.date.today())  # None si les lignes codées ne sont pas lues
```
`mrz.py` et `decision.py` n'utilisent que Python. `lecture.py` demande aussi `cahier/lecture/moteur.py`, `cahier/lecture/lignes.py`, `services/copie_propre.py` et le modèle de lecture.

Depuis NestJS, Laravel ou un téléphone, appeler l'API : `POST /identite/verifier`.

## Règles à garder
- Un numéro n'est jamais corrigé : essayer « O » à la place de « 0 » finit par donner un contrôle juste avec un faux numéro.
- Le nom et les prénoms n'ont pas de chiffre de contrôle : ils peuvent être mal lus.
- Un doute donne `a_verifier`, jamais un refus.
- Ni photo ni texte gardé, et rien de personnel dans les journaux.

**Historique** : 01/01/2027, création.
