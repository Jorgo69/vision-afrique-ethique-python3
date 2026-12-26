---
status: pending
---

# Instruction: Saisie, validation, corrections, dettes et export

## Architecture projection

```txt
.
├── cahier/
│   ├── service.py                ✅ enchaîne domaine et stockage
│   └── export.py                 ✅ CSV sans formule piégée
├── cahier/stockage/pages.py      ✅ brouillons
├── api/
│   ├── modeles_cahier.py         ✅ entrées et sorties strictes
│   └── endpoints/pages.py        ✅ saisie, contrôle, validation, correction, dettes, export
├── app.py                        ✏️ branche les routes
├── core/errors.py                ✏️ validation refusée, écriture inactive
├── docs/api/API.md               ✏️ mode d'emploi du cahier
└── tests/
    ├── test_parcours_cahier.py   ✅ parcours et refus
    ├── cahier/test_export.py     ✅ formules piégées, accents
    └── http/cahier.hurl          ✏️ parcours complet
```

## User Journey

```mermaid
flowchart TD
  A[Saisir une page] --> B[Brouillon avec raisons et suggestions]
  B --> C[Corriger le brouillon]
  C --> B
  B --> D[Valider en acceptant chaque raison]
  D --> E[Écritures dans les comptes]
  E --> F[Corriger ou annuler avec un motif]
  E --> G[Dettes par client]
  E --> H[Export CSV]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    Créer un cahier => clé reçue: 5: api
  section Happy path
    Saisir une page avec une erreur de calcul => raison et suggestion affichées: 5: api
    Corriger puis valider => écritures créées: 5: api
    Exporter => CSV avec les lignes actives: 5: api
  section Edge case - raison oubliée
    Constat non accepté => valider => refus avec les constats en cause: 1: api
  section Edge case - brouillon changé entre-temps
    Version ancienne => valider => 409, rien d'enregistré: 1: api
  section Edge case - formule piégée
    Client nommé =HYPERLINK(...) => exporter => texte neutralisé: 1: api
```

## Tasks to do

### `1)` Saisir et relire

> Même parcours que la future photo : le système propose, le commerçant décide.

1. Enregistrer un brouillon de 100 lignes au plus, puis renvoyer raisons et suggestions.
2. Numéroter les versions du brouillon, pour ne jamais valider autre chose que ce qui a été vu.

### `2)` Valider et corriger

1. Valider la page entière ou rien (M-08, M-09).
2. Corriger et annuler avec un motif, sans effacer l'ancienne écriture (M-06).
3. Prendre la date d'envoi et l'heure du serveur, jamais celles de l'appelant (F-04).

### `3)` Lire les comptes

1. Donner les dettes par client et le journal, par morceaux.
2. Exporter en CSV lisible par un tableur, en neutralisant les formules (F-05).

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | « 2 × 15 000, total 3 000 » revient avec sa raison et la suggestion 30 000, sans être corrigé d'office |
| 2 | Aucune écriture n'existe sans validation, et une correction laisse les deux versions visibles |
| 3 | Les dettes sont celles calculées par le domaine, et aucune cellule exportée n'est lue comme une formule |
