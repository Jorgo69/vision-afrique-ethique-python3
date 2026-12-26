---
status: pending
---

# Instruction: Regrouper et activer BLE001

## Architecture projection

```txt
.
├── api/endpoints/
│   ├── face.py       ✏️ une fonction commune, trois routes courtes
│   └── README.md     ✏️ rôle à jour
├── security.py       ✏️ erreurs attendues nommées dans verify_token
├── pyproject.toml    ✏️ BLE001 actif
├── DECISIONS.md      ✏️ nouvelle entrée
└── TASKS.md          ✏️ progression
```

## User Journey

```mermaid
flowchart TD
  A[Route extract, tokenize ou match] --> B[analyser_image]
  B --> C[Validation du fichier]
  C --> D[Analyse hors de la boucle]
  D -->|échec| E[Code d'erreur standard]
  D -->|visage trouvé| F[Suite propre à la route]
```

## Tasks to do

### `1)` Une seule traduction des erreurs

> Aujourd'hui les mêmes lignes sont écrites trois fois.

1. Enregistrer les réponses et la documentation OpenAPI actuelles.
2. Créer `analyser_image(image)` : valide, analyse, traduit les erreurs, refuse l'absence de visage.
3. L'appeler dans les trois routes. `/face/match` contrôle toujours le token avant l'image.
4. Comparer aux réponses enregistrées.

### `2)` Activer BLE001

> Interdire d'avaler une erreur inconnue en silence.

1. Un seul endroit est concerné : `verify_token`. Nommer les erreurs attendues, `VerificationError` et `ValueError`.
2. Activer la règle dans `pyproject.toml`.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Moins de 300 lignes, réponses et OpenAPI identiques avant et après, tests et hurl verts |
| 2 | `ruff` sans erreur avec BLE001, et les tokens abîmés de la phase 1 répondent comme avant |
