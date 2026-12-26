---
status: pending
---

# Instruction: Figer les réponses encore non testées

## Architecture projection

```txt
.
└── tests/
    └── test_contrat_api.py   ✏️ cas manquants
```

## User Journey

```mermaid
flowchart TD
  A[Repérer les lignes jamais exécutées] --> B[Écrire un test par réponse]
  B --> C[Vérifier qu'il passe sur le code actuel]
  C --> D[Casser la réponse exprès et voir le test échouer]
```

## Tasks to do

### `1)` Couvrir les erreurs oubliées

> Le comportement actuel devient la référence.

1. `EXTRACTION_FAILED` (500) sur les trois routes : visage renvoyé par le modèle avec des données inutilisables, qui lèvent `ValueError` puis `AttributeError`.
2. `HASHING_FAILED` (500) sur `/face/tokenize` : hachage en panne.
3. `INVALID_TOKEN_FORMAT` (422) sur `/face/match` : vérification en panne.
4. Token de `/face/match` abîmé mais avec le bon début, y compris caractère accentué, octet nul et texte très long : 200 et `match_found: false`, comme aujourd'hui.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | `face.py` exécuté à 100 % par les tests rapides, et chaque nouveau test échoue si on change la réponse qu'il protège |
