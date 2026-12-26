---
status: pending
---

# Instruction: Limites par appareil

## Architecture projection

```txt
.
├── core/config.py                ✏️ nouvelles limites réglables
├── services/
│   ├── debit.py                  ✏️ compteurs par appareil, par adresse et de création
│   └── execution.py              ✏️ places par appareil et par adresse
├── api/
│   ├── dependances.py            ✅ réservation de place, sortie de face.py (285 lignes)
│   └── endpoints/face.py         ✏️ utilise dependances.py
├── tests/
│   ├── test_debit.py             ✏️ mêmes règles sans appareil
│   ├── test_limites_appareil.py  ✅ partage d'adresse et abus
│   └── http/vitesse.hurl         ✏️ deux appareils, une adresse
└── docs/api/API.md               ✏️ tableau des limites
```

## User Journey

```mermaid
flowchart TD
  A[Demande] --> B{Adresse : plus de 300 par minute ?}
  B -->|oui| X[429]
  B -->|non| C{Appareil déclaré ?}
  C -->|oui| D{Plus de 30 par minute pour lui ?}
  C -->|non| E{Plus de 30 par minute sans appareil à cette adresse ?}
  D -->|oui| X
  E -->|oui| X
  D -->|non| F{Place libre dans la file ?}
  E -->|non| F
  F -->|non| Y[503]
  F -->|oui| G[Analyse]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    Créer deux appareils à la même adresse => deux numéros: 5: api
  section Happy path
    Épuiser les 30 demandes du premier => le second passe toujours: 5: api
  section Edge case - file accaparée
    3 analyses du même appareil en attente => en envoyer une 4e => 503, un autre appareil passe: 1: api
  section Edge case - création en masse
    20 appareils créés en une heure => en demander un 21e => 429: 1: api
  section Edge case - beaucoup d'appareils
    300 demandes par minute à une adresse => une de plus => 429 quel que soit l'appareil: 1: api
```

## Tasks to do

### `1)` Limiter chaque appareil

> Deux commerçants sur le même Wi-Fi ont chacun leurs demandes.

| Limite | Par appareil | Sans appareil, par adresse | Total par adresse |
|---|---|---|---|
| Demandes par minute | 30 | 30 | 300 |
| Places dans la file (21 en tout) | 3 | 3 | 15 |
| Appareils créés par heure | | | 20 |

1. Garder l'ordre : adresse, appareil, taille, puis lecture du contenu.
2. Garder 429 pour le débit et 503 pour la file, avec `Retry-After`.
3. Rendre les places dans tous les cas, comme en T-11.

### `2)` Vérifier qu'aucun contournement n'est gratuit

> Un attaquant peut créer 20 appareils par heure : le total par adresse doit suffire à le contenir.

1. Mesurer une charge réelle : un abuseur avec 20 appareils et un appareil honnête à une autre adresse.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Un appareil bloqué ne gêne ni un autre appareil à la même adresse, ni ses propres demandes déjà acceptées |
| 2 | Pendant l'abus, l'appareil honnête obtient ses réponses, et une seule adresse ne remplit jamais la file |
