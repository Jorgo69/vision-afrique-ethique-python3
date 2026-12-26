---
status: pending
---

# Instruction: Tests HTTP hurl/curl et documentation honnête

## Architecture projection

```txt
.
├── README.md               ✏️ promesses fausses retirées
├── ERRORS.md               ✏️ statuts E-002 et E-003
├── TASKS.md                ✏️ progression
├── app.py                  ✏️ description affichée dans /docs
├── docs/api/API.md         ✏️ limite de débit inexistante, limite du match
└── tests/http/
    ├── README.md           ✅ mode d'emploi
    ├── sante.hurl          ✅ / et /health
    ├── visage.hurl         ✅ extract, tokenize, match
    └── attaques.hurl       ✅ faux type, fichier vide, token abîmé, injection
```

## User Journey

```mermaid
flowchart TD
  A[Démarrer l'API] --> B[Lancer les fichiers hurl]
  B --> C[Contrôler un appel en curl]
  C --> D[Comparer la documentation au comportement réel]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    démarrer l'API en local => /health répond: 5: cli
  section Happy path
    envoyer une photo valide à tokenize => token reçu sans empreinte: 5: api
    comparer la même photo => match trouvé: 5: api
  section Edge case - fichier piégé
    texte déclaré en JPEG => envoyer à extract => 400 IMAGE_CORRUPTED: 1: api
  section Edge case - token injecté
    texte SQL comme token => envoyer à match => 400 INVALID_TOKEN_FORMAT: 1: api
  section Teardown
    arrêter l'API démarrée => port libéré: 5: cli
```

## Tasks to do

### `1)` Écrire les tests HTTP

> Rejouer l'API réelle, y compris les entrées hostiles.

1. Écrire les trois fichiers hurl.
2. Contrôler un parcours en curl.

### `2)` Corriger la documentation

> Ne promettre que ce qui existe.

1. Retirer le rate limiting, les liens morts et le compte de tests figé.
2. Indiquer que `/match` ne reconnaît que le fichier identique et n'est pas prêt pour l'authentification ou le paiement.
3. Signaler que `/extract` renvoie l'empreinte brute.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Les parcours valides répondent comme avant, et chaque entrée hostile reçoit l'erreur prévue |
| 2 | Aucune fonction annoncée n'est absente du code |
