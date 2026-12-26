---
status: done
---

# Instruction: Dépendances web à jour

## Architecture projection

```txt
.
├── requirements.txt   ✏️ fastapi, starlette, python-multipart, pydantic, python-dotenv, pillow, pytest
└── tests/             ✏️ seulement si une bibliothèque a changé de comportement
```

## User Journey

```mermaid
flowchart TD
  A[Enregistrer les réponses actuelles] --> B[Installer dans un environnement neuf]
  B --> C[Suite complète et hurl]
  C -->|vert| D[Mettre à jour le venv du projet]
  C -->|rouge| E[Corriger ou garder une version plus ancienne mais corrigée]
```

## Tasks to do

### `1)` Mettre à jour sans rien casser

> 18 failles publiques touchent les versions actuelles de python-multipart, starlette, python-dotenv et pytest.

1. Essayer dans un environnement séparé : le `venv` du projet reste intact jusqu'au vert.
2. Figer les versions exactes, dont Pillow, aujourd'hui installé par une autre bibliothèque sans être déclaré.
3. Laisser insightface, onnxruntime, numpy et opencv inchangés.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Aucune faille connue avec correctif dans les dépendances figées (base OSV), suite et hurl verts, 36 réponses identiques, écarts d'OpenAPI expliqués un par un |
