---
status: pending
---

# Instruction: Typage strict, ruff et couverture

## Architecture projection

```txt
.
├── pyproject.toml                  ✅ configuration mypy, ruff, couverture
├── requirements-dev.txt            ✅ outils de vérification, versions figées
├── app.py                          ✏️ types de retour
├── security.py                     ✏️ type du token
├── core/
│   ├── README.md                   ✅ inventaire
│   └── models.py                   ✏️ "example" devient "examples"
├── services/
│   ├── README.md                   ✅ inventaire
│   └── face_extractor.py           ✏️ types précis
└── api/endpoints/
    ├── README.md                   ✅ inventaire
    └── face.py                     ✏️ types de retour
```

## User Journey

```mermaid
flowchart TD
  A[Modifier du code] --> B[mypy strict et ruff]
  B -->|erreur| A
  B -->|vert| C[Tests et couverture]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    installer les outils figés => outils disponibles: 5: cli
  section Happy path
    lancer mypy strict => 0 erreur au lieu de 21: 5: cli
    lancer ruff => 0 erreur: 5: cli
    lancer la suite avec couverture => taux affiché: 5: cli
  section Edge case - type faux
    mauvais type introduit => lancer mypy => erreur signalée: 1: cli
```

## Tasks to do

### `1)` Installer et configurer les outils

> Une configuration unique, versions figées.

1. Ajouter mypy, ruff, pytest-cov.
2. Exclure les fichiers `* copy.py`, sans les supprimer.

### `2)` Corriger les erreurs de typage

> 21 erreurs mypy ramenées à 0.

1. Vérifier que le token garde exactement la même forme dans la réponse JSON.
2. Limiter toute exception de typage à `insightface`, qui n'est pas typé.

### `3)` Mesurer la couverture

> Connaître le point de départ.

1. Noter le taux dans `TASKS.md`, cible 80 %.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Un type volontairement faux est refusé |
| 2 | Aucune erreur stricte, et les réponses de l'API sont inchangées |
| 3 | Le taux de couverture est mesuré et noté |
