---
status: done
---

# Instruction: Du texte lu aux lignes du cahier

## Architecture projection

```txt
.
├── cahier/lecture/
│   ├── chiffres.py      ✏️ vient de bancs/ocr
│   ├── nombres.py       ✅ nombres et mots d'une ligne
│   ├── dates.py         ✅ dates écrites
│   └── analyse.py       ✅ texte vers Page
├── cahier/domaine/      ✏️ champs à confirmer
└── tests/cahier/lecture ✅
```

## User Journey

```mermaid
flowchart TD
  A[Texte lu] --> B[Dates, ventes, remboursements, total]
  B --> C[Champs à confirmer ou illisibles]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Happy path
    Ligne « Awa 3 savon 45 000 reste 15 000 » => vente à confirmer: 5: test
  section Edge case - chiffres abîmés
    « 2% soo » => total illisible: 1: test
```

## Tasks to do

1. Comprendre ventes, remboursements, dates et total de page.
2. Marquer chaque montant lu « à confirmer », et le garder dans le journal.
3. Déclarer illisible tout ce qui contient un chiffre et n'est pas compris.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Les pages artificielles exactes donnent les bonnes lignes |
| 2 | Aucune ligne lue ne se valide sans accepter chaque montant |
| 3 | Aucun chiffre écrit ne disparaît sans être signalé, sur du texte quelconque |
