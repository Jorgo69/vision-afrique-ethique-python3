---
status: pending
---

# Instruction: Montants et quantités exacts

## Architecture projection

```txt
.
├── requirements-dev.txt            ✏️ hypothesis, crosshair-tool
├── pyproject.toml                  ✏️ cahier dans mypy et la couverture, Any interdit dans cahier
├── cahier/
│   ├── README.md                   ✅ rôle du module
│   ├── __init__.py                 ✅ paquet
│   └── domaine/
│       ├── README.md               ✅ inventaire et règles couvertes
│       ├── __init__.py             ✅ paquet
│       ├── montant.py              ✅ francs CFA entiers (M-01)
│       └── quantite.py             ✅ quantités exactes en millièmes
└── tests/cahier/
    ├── README.md                   ✅ inventaire
    ├── __init__.py                 ✅ paquet
    ├── test_montant.py             ✅ unitaires et propriétés
    ├── test_quantite.py            ✅ unitaires et propriétés
    └── test_isolement.py           ✅ le domaine n'importe que la bibliothèque standard
```

## User Journey

```mermaid
flowchart TD
  A[Valeur lue] --> B{Entier valide ?}
  B -->|oui| C[Montant ou quantité]
  B -->|non| D[Refus explicite]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    installer les outils => outils disponibles: 5: cli
  section Happy path
    additionner des montants => total exact: 5: cli
    multiplier 2,5 par 1000 F => 2500 F: 5: cli
  section Edge case - nombre à virgule
    montant 10.5 ou booléen => construire => refus: 1: cli
  section Edge case - produit non entier
    2,5 fois 333 F => multiplier => résultat signalé non entier, jamais arrondi: 1: cli
```

## Tasks to do

### `1)` Installer les outils de vérification

> Hypothesis et CrossHair figés, utilisés seulement en développement.

1. Ajouter les versions testées et étendre mypy à `cahier`.

### `2)` Écrire les montants

> Impossible de créer un montant faux.

1. Écrire les tests et les voir échouer.
2. Refuser virgule, booléen, négatif et valeur au-delà du plafond.

### `3)` Écrire les quantités

> Demi-kilos et fractions décimales exacts.

1. Écrire les tests et les voir échouer.
2. Multiplier une quantité par un prix sans jamais arrondir en silence.

### `4)` Garantir l'isolement

> Le domaine ne dépend de rien d'extérieur.

1. Refuser par un test tout import hors bibliothèque standard.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Un bug volontaire dans un calcul est trouvé par CrossHair |
| 2 | Aucun montant à virgule, négatif ou hors plafond ne peut exister |
| 3 | Un produit non entier est signalé, jamais arrondi |
| 4 | Un import extérieur ajouté au domaine fait échouer les tests |
