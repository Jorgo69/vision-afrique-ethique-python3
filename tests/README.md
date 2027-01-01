<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 12:46
 * @ Description: Rôle, inventaire et mode d'emploi des tests
 */
-->

# tests

**Rôle** : tests automatiques de l'API et des tokens.

## Lancer
```bash
venv/bin/python -m services.modeles         # une seule fois : modèles de visage
venv/bin/python -m pytest -m "not modele"   # rapides, sans modèle
venv/bin/python -m pytest -m modele         # avec le modèle de visage
venv/bin/python -m pytest                   # tout
venv/bin/python -m pytest --cov             # avec la couverture
venv/bin/python -m mypy                     # typage strict
venv/bin/python -m ruff check               # qualité du code
```

Sur un PC déjà chargé, plafonner la mémoire : si un test déborde, lui seul s'arrête (E-017).
```bash
systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 venv/bin/python -m pytest
```

## Inventaire
| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `conftest.py` | Client HTTP, images, chargement du modèle à la demande | Ibra Le Jorgo | 11/2025, modifié le 26/12/2026 |
| `test_contrat_api.py` | Statuts et codes d'erreur des routes visage, avec un faux modèle | Ibra Le Jorgo | 26/12/2026 |
| `test_analyse_non_bloquante.py` | L'API répond pendant une analyse | Ibra Le Jorgo | 26/12/2026 |
| `test_config.py` | Secrets obligatoires, démarrage refusé sinon | Ibra Le Jorgo | 26/12/2026 |
| `test_security.py` | Chiffrement des tokens, falsifications, changement de clé, seuil | Ibra Le Jorgo | 26/12/2026 |
| `test_moteur_visage.py` | Vrais modèles : variations d'une photo, photos refusées | Ibra Le Jorgo | 27/12/2026 |
| `test_modeles.py` | Modèle absent ou modifié : démarrage refusé | Ibra Le Jorgo | 27/12/2026 |
| `test_installation.py` | Choix du modèle selon la machine, lecture précise en arrière-plan | Ibra Le Jorgo | 01/01/2027 |
| `test_defi.py` | Défi : ordres, falsifications, expiration, rejeu, demandes simultanées | Ibra Le Jorgo | 27/12/2026 |
| `test_pose.py` | Sens de la tête, photos plates inclinées | Ibra Le Jorgo | 27/12/2026 |
| `test_preuve_de_vie.py` | Enregistrer et vérifier avec preuve de vie : contrat et attaques | Ibra Le Jorgo | 27/12/2026 |
| `test_tokenization.py` | `/face/tokenize` | Ibra Le Jorgo | 11/2025, modifié le 26/12/2026 |
| `test_matching.py` | `/face/match` : même personne, autre personne | Ibra Le Jorgo | 11/2025, modifié le 27/12/2026 |
| `test_health.py` | `/` et `/health` | Ibra Le Jorgo | 11/2025, modifié le 26/12/2026 |
| `test_envois_pieges.py` | Images géantes, faux formats, envois énormes sur un vrai serveur | Ibra Le Jorgo | 26/12/2026 |
| `test_copie_propre.py` | Copie sans métadonnées, réduction | Ibra Le Jorgo | 26/12/2026 |
| `test_debit.py` | Débit par adresse et file d'attente | Ibra Le Jorgo | 26/12/2026 |
| `test_api_montee.py` | Mêmes limites quand l'API est servie sous `/api` (E-022) | Ibra Le Jorgo | 01/01/2027 |
| `test_guide.py` | Conseils donnés en direct devant la caméra | Ibra Le Jorgo | 01/01/2027 |
| `test_suivi.py` | Numéro de demande, journaux sans donnée personnelle | Ibra Le Jorgo | 26/12/2026 |
| `test_appareil.py` | Numéro d'appareil signé et falsifications | Ibra Le Jorgo | 26/12/2026 |
| `test_acces_cahier.py` | Clé et code de secours d'un cahier, croisements entre cahiers | Ibra Le Jorgo | 27/12/2026 |
| `test_acces_visage.py` | Clé d'accès aux routes du visage | Ibra Le Jorgo | 27/12/2026 |
| `test_identite.py` | Contrôle d'identité : verdicts, refus, lecture de pièces fictives | Ibra Le Jorgo | 01/01/2027 |
| `test_conversion.py` | PDF, HEIC et autres formats, fichiers piégés, scan complet | Ibra Le Jorgo | 01/01/2027 |
| `test_idempotence.py` | Envois répétés ou simultanés | Ibra Le Jorgo | 27/12/2026 |
| `test_parcours_cahier.py` | Saisie, validation, corrections, dettes, refus | Ibra Le Jorgo | 27/12/2026 |
| `test_saisie_cahier.py` | Saisies mal formées, doublons, noms proches | Ibra Le Jorgo | 27/12/2026 |
| `test_photo_cahier.py` | Photo : lecture, renvoi, doublon, refus | Ibra Le Jorgo | 27/12/2026 |
| `outils_cahier.py` | Cahier utilisé comme par une application | Ibra Le Jorgo | 27/12/2026 |
| `test_parcours.py` | Suivi : accord, vie privée, effacement, rapport | Ibra Le Jorgo | 27/12/2026 |
| `test_application.py` | Page du cahier : protections, limites, rien hors du dossier | Ibra Le Jorgo | 27/12/2026 |
| `navigateur/` | Parcours complet dans Chromium | Ibra Le Jorgo | 27/12/2026 |
| `test_limites_appareil.py` | Limites par appareil et par adresse | Ibra Le Jorgo | 26/12/2026 |
| `pieges.py` | Fabrique les fichiers piégés | Ibra Le Jorgo | 26/12/2026 |
| `cahier/` | Tests du module cahier | Ibra Le Jorgo | 26/12/2026 |
| `bancs/` | Tests des mesures des bancs d'essai | Ibra Le Jorgo | 26/12/2026 |
| `identite/` | Tests de la brique identité | Ibra Le Jorgo | 01/01/2027 |
| `http/` | Tests de bout en bout avec hurl | Ibra Le Jorgo | 26/12/2026 |
| `fixtures/` | Photo de test et fichiers piégés | Ibra Le Jorgo | 11/2025 |

## Historique
- **26/12/2026** : suite réparée (E-002), tests rapides séparés, défaut E-001 documenté.
- **27/12/2026** : YuNet et SFace. `test_extraction.py` retiré avec sa route ; ses cas étaient déjà dans `test_contrat_api.py` et `test_tokenization.py`.

## Décisions
- Un test sans marqueur `modele` qui touche au modèle échoue : les tests rapides le restent.
- E-001 était en `xfail(strict=True)` jusqu'à sa correction le 27/12/2026. Aucun échec attendu depuis.
