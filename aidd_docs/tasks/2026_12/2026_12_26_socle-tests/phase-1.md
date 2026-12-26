---
status: pending
---

# Instruction: Tests réparés et défaut du match documenté

## Architecture projection

```txt
.
├── pytest.ini                  ✏️ marqueur "modele"
└── tests/
    ├── README.md               ✅ inventaire du dossier
    ├── conftest.py             ✏️ fonction de chargement existante, modèle chargé à la demande
    ├── test_extraction.py      ✏️ marqueurs
    ├── test_health.py          ✏️ ne dépend plus d'un modèle déjà chargé
    ├── test_matching.py        ✏️ marqueurs et test du défaut
    ├── test_tokenization.py    ✏️ marqueurs
    └── test_security.py        ✅ tests unitaires du hachage, sans modèle
```

## User Journey

```mermaid
flowchart TD
  A[Lancer les tests rapides] --> B[Retour sans charger le modèle]
  B --> C[Lancer les tests avec modèle]
  C --> D[Suite verte, défaut du match affiché en xfail]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    préparer photo de test et variante recompressée => fichiers prêts: 5: cli
  section Happy path
    lancer toute la suite => 15 tests existants verts: 5: cli
    lancer le test du défaut => échec attendu signalé: 5: cli
  section Edge case - modèle absent
    modèle non chargé => lancer les tests rapides => verts sans chargement: 1: cli
```

## Tasks to do

### `1)` Réparer la suite

> Les 15 tests existants repassent.

1. Constater l'échec actuel (E-002).
2. Remplacer l'import supprimé dans `conftest.py`.
3. Charger le modèle seulement pour les tests qui en ont besoin.

### `2)` Documenter le défaut du match

> Le bug E-001 est visible dans la suite.

1. Tester une photo recompressée en q90 contre le token de l'original.
2. Marquer `xfail(strict=True)` avec renvoi à E-001 et D-002.

### `3)` Tester le hachage seul

> `security.py` est couvert sans modèle.

1. Même vecteur accepté, vecteur différent refusé, token abîmé refusé.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Les 15 tests existants passent sans que leurs vérifications soient affaiblies |
| 2 | Le défaut apparaît comme échec attendu ; s'il disparaît, la suite échoue et demande de retirer le marqueur |
| 3 | Les tests rapides passent sans charger le modèle |
