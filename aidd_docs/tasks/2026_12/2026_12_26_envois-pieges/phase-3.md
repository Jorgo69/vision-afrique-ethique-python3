---
status: pending
---

# Instruction: Envois massifs

## Architecture projection

```txt
.
├── core/
│   ├── config.py               ✏️ ANALYSES_EN_ATTENTE, DEBIT_PAR_MINUTE
│   └── errors.py               ✏️ TOO_MANY_REQUESTS, SERVER_BUSY
├── services/
│   ├── execution.py            ✏️ file d'attente limitée
│   └── debit.py                ✅ compteur par adresse
├── api/endpoints/face.py       ✏️ débit vérifié avant l'analyse
├── tests/test_debit.py         ✅ limites, remise à zéro, adresses séparées
└── docs/api/API.md             ✏️ nouvelles réponses 429 et 503
```

## User Journey

```mermaid
flowchart TD
  A[Demande] --> B{Plus de 30 par minute ?}
  B -->|oui| X[429 et délai à attendre]
  B -->|non| C{20 analyses déjà en attente ?}
  C -->|oui| Y[503 et délai à attendre]
  C -->|non| D[Analyse]
```

## Tasks to do

### `1)` Limiter la file d'attente

> Elle est sans limite depuis T-09 : chaque demande en attente garde son image en mémoire.

1. Au-delà de 20 en attente, répondre 503 `SERVER_BUSY` avec `Retry-After`.
2. Libérer la place dans tous les cas, erreur ou appelant parti compris.

### `2)` Limiter le débit

> Une seule adresse ne doit pas occuper toute la file.

1. 30 demandes par minute et par adresse, réglable, puis 429 `TOO_MANY_REQUESTS` avec `Retry-After`.
2. Ignorer `X-Forwarded-For`. `/` et `/health` ne sont pas limités.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | La 21e demande en attente reçoit 503 aussitôt, et la file se vide normalement ensuite |
| 2 | La 31e demande reçoit 429, une autre adresse passe, changer `X-Forwarded-For` ne contourne rien |
