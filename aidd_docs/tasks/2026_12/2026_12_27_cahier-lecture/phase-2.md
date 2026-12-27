---
status: done
---

# Instruction: Doublons et noms déjà connus

## Architecture projection

```txt
.
├── cahier/domaine/doublon.py    ✅ page déjà dans les comptes
├── cahier/domaine/noms.py       ✅ nom proche d'un client connu
├── cahier/domaine/{page,validation}.py ✏️ raison « déjà saisie »
└── cahier/service.py            ✏️ compare au journal
```

## User Journey

```mermaid
flowchart TD
  A[Brouillon] --> B{Déjà dans les comptes ?}
  B -->|oui| C[Accord demandé]
  B -->|non| D[Validation normale]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Happy path
    Page nouvelle => aucune alerte: 5: api
  section Edge case - page déjà validée
    Même contenu => alerte, refus sans accord: 1: api
```

## Tasks to do

1. Alerter quand une page ressemble à des écritures actives (F-02).
2. Proposer un client connu quand le nom est presque le même, sans jamais l'appliquer.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Une page validée deux fois exige un accord explicite |
| 2 | « Kofi » propose « Koffi », et la ligne reste inchangée |
