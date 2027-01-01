<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 13:12
 * @ Description: Inventaire et mode d'emploi des tests HTTP
 */
-->

# tests/http

**Rôle** : tests de bout en bout, joués avec [hurl](https://hurl.dev) (gratuit, Apache-2.0) contre une API démarrée.

```bash
ENVIRONMENT=development venv/bin/python -m uvicorn app:app --port 8010 --no-proxy-headers --no-access-log
# dans un autre terminal, à la racine du projet :
hurl --test --jobs 1 --file-root . --max-time 120 --variable base_url=http://localhost:8010 tests/http/*.hurl
```

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `sante.hurl` | `/` et `/health` | Ibra Le Jorgo | 26/12/2026 |
| `visage.hurl` | Parcours complet avec le vrai modèle | Ibra Le Jorgo | 26/12/2026 |
| `attaques.hurl` | Entrées hostiles | Ibra Le Jorgo | 26/12/2026 |
| `appareil.hurl` | Numéro d'appareil | Ibra Le Jorgo | 26/12/2026 |
| `cahier.hurl` | De la page saisie à l'export | Ibra Le Jorgo | 27/12/2026 |
| `photo-cahier.hurl` | Photo lue par le vrai moteur | Ibra Le Jorgo | 27/12/2026 |
| `application.hurl` | Page du cahier, récupération par le seul code | Ibra Le Jorgo | 27/12/2026 |
| `parcours.hurl` | Suivi avec et sans accord | Ibra Le Jorgo | 27/12/2026 |
| `preuve-de-vie.hurl` | Défi : même photo quatre fois, rejeu, défi inventé, fichier piégé | Ibra Le Jorgo | 27/12/2026 |
| `identite.hurl` | Contrôle d'identité : même photo quatre fois, fichier piégé, défi inventé | Ibra Le Jorgo | 01/01/2027 |
| `vitesse.hurl` | Débit limité | Ibra Le Jorgo | 26/12/2026 |

**Historique** : 26/12/2026, création (T-01, phase 3).

**Décision** : une requête à la fois (`--jobs 1`), pour ménager le processeur. `vitesse.hurl` passe en dernier, car il bloque l'adresse : attendre une minute ou relancer l'API avant de rejouer les tests.
