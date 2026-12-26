---
status: pending
---

# Instruction: Page, validation humaine et journal

## Architecture projection

```txt
.
├── TASKS.md                    ✏️ progression et mesures
├── cahier/domaine/
│   ├── README.md               ✏️ inventaire
│   ├── page.py                 ✅ total de page (M-04)
│   ├── validation.py           ✅ décision humaine et raisons acceptées (M-08, M-09)
│   └── journal.py              ✅ ajout seul, corrections, soldes (M-06)
└── tests/cahier/
    ├── README.md               ✏️ inventaire
    ├── test_page.py            ✅ somme et total écrit
    ├── test_validation.py      ✅ rien n'entre sans validation
    ├── test_journal.py         ✅ historique intact, soldes justes
    └── test_parcours.py        ✅ une page complète, de la lecture au solde
```

## User Journey

```mermaid
flowchart TD
  A[Page contrôlée] --> B{Raisons restantes ?}
  B -->|non| C[Le commerçant valide]
  B -->|oui| D[Il corrige ou accepte chaque raison]
  D --> C
  C --> E[Journal, ajout seul]
  E --> F[Dette de chaque client]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    préparer une page de trois lignes => page prête: 5: cli
  section Happy path
    valider la page => trois écritures au journal: 5: cli
    rembourser une partie => dette réduite d'autant: 5: cli
    corriger une écriture => ancienne conservée, solde corrigé: 5: cli
  section Edge case - rabais non accepté
    ligne incohérente => valider sans accepter la raison => refus: 1: cli
  section Edge case - double correction
    écriture déjà corrigée => corriger encore l'ancienne => refus: 1: cli
```

## Tasks to do

### `1)` Contrôler la page

> La somme des lignes est comparée au total écrit.

1. Tester total juste, faux, absent et ligne au total illisible.

### `2)` Valider

> Seule une décision humaine produit une écriture.

1. Exiger l'acceptation explicite de chaque raison restante, et la conserver.

### `3)` Tenir le journal

> Rien n'est modifié ni effacé.

1. Corriger en annulant l'ancienne écriture par une nouvelle.
2. Calculer la dette d'un client à partir des écritures.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Une page dont le total écrit diffère de la somme est à vérifier |
| 2 | Aucune ligne non validée ne peut atteindre le journal |
| 3 | Quelle que soit la suite d'opérations, les anciennes écritures restent identiques et la dette est exacte |
