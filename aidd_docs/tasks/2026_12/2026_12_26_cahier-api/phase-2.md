---
status: pending
---

# Instruction: Accès au cahier et envois sans doublon

## Architecture projection

```txt
.
├── cahier/stockage/
│   ├── acces.py                  ✅ création de cahier et vérification de la clé
│   ├── idempotence.py            ✅ réponses déjà données
│   └── tables.py                 ✏️ clés d'accès et d'idempotence
├── migrations/                   ✏️ nouvelles tables
├── api/
│   ├── dependances.py            ✏️ cahier autorisé, clé d'idempotence
│   └── endpoints/cahiers.py      ✅ créer, changer la clé, supprimer
├── app.py                        ✏️ branche les routes
├── core/errors.py                ✏️ accès refusé, clé absente ou réutilisée
├── services/taille_requete.py    ✏️ 256 Ko au plus pour le JSON
└── tests/
    ├── test_acces_cahier.py      ✅ F-07
    ├── test_idempotence.py       ✅ coupures, envois simultanés
    └── http/cahier.hurl          ✅ création et accès
```

## User Journey

```mermaid
flowchart TD
  A[POST /cahiers] --> B[Clé d'accès affichée une seule fois]
  B --> C[Demande avec la clé et Idempotency-Key]
  C --> D{Clé d'accès juste pour ce cahier ?}
  D -->|non| E[404, comme un cahier inexistant]
  D -->|oui| F{Idempotency-Key déjà vue ?}
  F -->|non| G[Action et réponse enregistrées ensemble]
  F -->|même contenu| H[Première réponse renvoyée]
  F -->|autre contenu| I[Refus 422]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    Créer deux cahiers => deux clés: 5: api
  section Happy path
    Renvoyer la même demande après une coupure => même réponse, une seule action: 5: api
  section Edge case - cahier d'un autre
    Clé du cahier A => lire le cahier B => 404: 1: api
  section Edge case - envois simultanés
    20 envois avec la même clé => les lancer ensemble => une seule action: 1: api
  section Edge case - clé réutilisée
    Même Idempotency-Key, autre contenu => envoyer => 422: 1: api
```

## Tasks to do

### `1)` Protéger chaque cahier

> Seul celui qui a la clé lit ou écrit dans le cahier.

1. Donner une clé au hasard à la création, et n'en garder que l'empreinte.
2. La recevoir dans `Authorization: Bearer`, jamais dans l'adresse web.
3. Répondre de la même façon pour un cahier absent et un cahier interdit.
4. Permettre de changer la clé et de supprimer le cahier entier.
5. Donner un code de secours à la création. L'utiliser crée une nouvelle clé et bloque l'ancienne. Limiter fortement les essais.

### `2)` Ne jamais enregistrer deux fois

> Le réseau coupe, l'application renvoie : une seule vente doit exister.

1. Exiger `Idempotency-Key` sur toutes les routes qui écrivent.
2. Enregistrer l'action et sa réponse dans la même transaction, avec un verrou dès le début.
3. Oublier les clés après 30 jours.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Aucune combinaison de clé et de cahier ne donne accès au cahier d'un autre, et la clé n'apparaît ni en base ni dans les journaux |
| 2 | 20 envois simultanés, ou un renvoi après redémarrage, créent une seule action et donnent la même réponse |
