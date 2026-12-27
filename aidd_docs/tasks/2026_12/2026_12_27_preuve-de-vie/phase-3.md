---
status: in-progress
---

# Instruction: Page de capture et mesure sur de vraies attaques

## Architecture projection

```txt
.
├── client/preuve-de-vie/
│   ├── README.md                 ✅ mode d'emploi, accord des personnes
│   └── index.html                ✅ caméra, ordres à suivre, résultat
├── bancs/vivant/
│   ├── README.md                 ✅ protocole et résultats
│   ├── rejouer.py                ✅ rejoue les captures, avec et sans MiniFASNet
│   └── mesures.py                ✅ attaques acceptées par type, vraies personnes refusées
├── tests/bancs/test_vivant.py    ✅ calculs vérifiés à la main
├── DECISIONS.md                  ✏️ réglages retenus, MiniFASNet gardé ou non
└── README.md, docs/api/API.md    ✏️ ce qui est arrêté, ce qui ne l'est pas
```

## User Journey

```mermaid
flowchart TD
  A[Page ouverte sur le PC] --> B[Vraie personne]
  A --> C[Photo imprimée]
  A --> D[Photo sur un écran]
  A --> E[Vidéo sur un écran]
  B --> F[Captures gardées sur le PC]
  C --> F
  D --> F
  E --> F
  F --> G[Taux d'erreur par type]
  G --> H{MiniFASNet améliore ?}
  H -->|oui| I[Ajouté]
  H -->|non| J[Écarté]
```

## Wireframe

```txt
+----------------------------------+
|  Preuve de vie                   |
|  +----------------------------+  |
|  |                            |  |
|  |          caméra            |  |
|  |        (  visage  )        |  |
|  |                            |  |
|  +----------------------------+  |
|  Tournez la tête à DROITE        |
|  Étape 2 sur 4    [==--]         |
|  [ Recommencer ]                 |
+----------------------------------+
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    Lancer l'API et ouvrir la page => caméra visible: 5: browser
  section Happy path
    Suivre les 4 ordres => personne acceptée: 5: browser
  section Edge case - photo imprimée
    Présenter une photo imprimée => suivre les ordres => refus: 1: browser
  section Edge case - caméra refusée
    Refuser l'accès à la caméra => message clair: 1: browser
  section Teardown
    Effacer les captures d'une personne => plus aucun fichier à elle: 5: system
```

## Tasks to do

### `1)` Créer la page de capture

> Essayer pour de vrai, et récolter de quoi mesurer.

1. Une seule page, sans bibliothèque, ouverte sur le PC. La prise se déclenche seule quand la tête est stable.
2. Garder les captures seulement si la personne coche son accord, dans `donnees-privees/`, sans nom.

### `2)` Mesurer

> Barres proposées, à valider avant la mesure.

| Mesure | Barre |
|---|---|
| Photo imprimée acceptée | 0 sur 60 essais |
| Photo sur un écran acceptée | 0 sur 60 essais |
| Vraie personne refusée | 10 % au plus, deuxième essai non compté |
| Vidéo sur un écran | Mesurée et publiée, sans barre : elle peut passer |

1. Rejouer les mêmes captures avec et sans MiniFASNet, et comparer.
2. Donner les résultats avec leur marge : 0 sur 60 veut dire « moins de 6 % environ », pas « impossible ».

### `3)` Écrire ce qui n'est pas arrêté

1. Vidéo, plusieurs photos sous différents angles, masque, fausse caméra.
2. Garder l'avertissement : pas seul pour un paiement ou un accès.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Une personne qui n'a jamais vu la page réussit sans aide |
| 2 | Chaque type d'attaque a son taux, son nombre d'essais et sa marge |
| 3 | Aucune promesse du README ne dépasse la mesure |
