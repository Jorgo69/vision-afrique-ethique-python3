---
status: pending
---

# Instruction: Enregistrer et vérifier avec preuve de vie

## Architecture projection

```txt
.
├── api/endpoints/
│   ├── vivant.py                 ✅ /face/defis, /face/enregistrer, /face/verifier
│   └── README.md                 ✏️ inventaire
├── services/preuve_de_vie.py     ✅ une photo par ordre, même personne partout
├── api/description.py            ✏️ parcours avec preuve de vie
├── core/
│   ├── errors.py                 ✏️ mauvais mouvement, personnes différentes
│   └── models.py                 ✏️ réponse du défi
├── app.py                        ✏️ nouvelles routes
├── docs/api/API.md               ✏️ mode d'emploi
└── tests/
    ├── test_preuve_de_vie.py     ✅ règles et contrat HTTP
    └── http/vivant.hurl          ✅ parcours et attaques
```

## User Journey

```mermaid
flowchart TD
  A[POST /face/defis] --> B[4 ordres]
  B --> C[4 photos]
  C --> D{Défi valable ?}
  D -->|non| X[Refus : redemander un défi]
  D -->|oui| E{Chaque photo suit son ordre ?}
  E -->|non| Y[Refus : numéro de la photo et conseil]
  E -->|oui| F{Même personne partout ?}
  F -->|non| Z[Refus]
  F -->|oui| G[Enregistrer : token]
  F -->|oui| H[Vérifier : oui ou non]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    Demander un défi => 4 ordres reçus: 5: api
  section Happy path
    Envoyer 4 photos conformes => token, puis même personne reconnue: 5: api
  section Edge case - même photo quatre fois
    Une seule photo envoyée 4 fois => vérifier => refus: 1: api
  section Edge case - photo plate pivotée
    Une photo inclinée à chaque ordre => vérifier => refus: 1: api
  section Edge case - deux personnes
    Une des photos montre quelqu'un d'autre => vérifier => refus: 1: api
  section Edge case - rejeu
    Même défi et mêmes photos une deuxième fois => refus: 1: api
```

## Tasks to do

### `1)` Vérifier les quatre photos

> Le défi doit être réussi par la personne du token, et par elle seule.

1. Appliquer à chaque photo les contrôles actuels : fichier, visage unique, taille, netteté.
2. Vérifier le sens de la tête pour chaque ordre.
3. Comparer toutes les photos entre elles, puis au token, avec le seuil de D-046.
4. Utiliser le défi avant l'analyse, pour qu'il ne puisse pas être rejoué pendant ce temps.

### `2)` Ouvrir les routes

1. `/face/enregistrer` donne un token, `/face/verifier` répond oui ou non.
2. Garder 10 Mo au total pour les 4 photos, une seule place dans la file, et les limites de débit actuelles.
3. Dire quelle photo refaire. Ne jamais donner de score.
4. Prévenir l'application de ne pas envoyer d'image en miroir : gauche et droite seraient inversées.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Une seule photo, même inclinée, recadrée ou en miroir, ne réussit jamais le défi dans les tests |
| 2 | `/face/tokenize` et `/face/match` répondent exactement comme avant |
