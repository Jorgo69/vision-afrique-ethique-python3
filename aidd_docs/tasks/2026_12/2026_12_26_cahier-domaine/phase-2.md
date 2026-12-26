---
status: pending
---

# Instruction: Lignes et règles de cohérence

## Architecture projection

```txt
.
├── cahier/domaine/
│   ├── README.md               ✏️ inventaire
│   ├── ligne.py                ✅ vente et remboursement, valeurs lues ou illisibles
│   ├── coherence.py            ✅ règles M-02, M-03, M-07, M-10, M-11
│   └── suggestion.py           ✅ valeurs calculées proposées (M-05, M-12)
└── tests/cahier/
    ├── README.md               ✏️ inventaire
    ├── test_ligne.py           ✅ construction des lignes
    ├── test_coherence.py       ✅ un cas vrai et un cas faux par règle, propriétés
    └── test_suggestion.py      ✅ une suggestion ne modifie jamais la ligne
```

## User Journey

```mermaid
flowchart TD
  A[Ligne lue] --> B[Appliquer toutes les règles]
  B -->|aucune raison| C[Cohérente]
  B -->|une ou plusieurs raisons| D[À vérifier, avec les raisons]
  D --> E[Suggestions visibles]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    fixer la date d'envoi => date de référence connue: 5: cli
  section Happy path
    vente 2 x 15000 = 30000, payé 20000, reste 10000 => cohérente: 5: cli
    remboursement de 5000 par une cliente => cohérente: 5: cli
  section Edge case - zéro oublié
    total 3000 au lieu de 30000 => contrôler => à vérifier et 30000 suggéré: 1: cli
  section Edge case - valeur illisible
    total illisible => contrôler => à vérifier, total calculé suggéré: 1: cli
  section Edge case - date future
    date après l'envoi => contrôler => à vérifier: 1: cli
```

## Tasks to do

### `1)` Décrire les lignes

> Une valeur absente, illisible ou lue sont trois choses différentes.

1. Écrire les tests et les voir échouer.
2. Modéliser vente et remboursement, non modifiables.

### `2)` Appliquer les règles

> Toutes les raisons sont renvoyées, pas seulement la première.

1. Tester chaque règle avec un cas vrai et un cas faux.
2. Vérifier par propriétés et contre-exemples les règles de calcul.

### `3)` Proposer sans imposer

> Une valeur calculée reste une suggestion.

1. Suggérer la valeur manquante quand une seule réponse est possible.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Une valeur illisible n'est jamais confondue avec zéro ou avec une valeur absente |
| 2 | Une ligne est cohérente si et seulement si aucune règle applicable n'est violée |
| 3 | La ligne d'origine est identique après suggestion |
