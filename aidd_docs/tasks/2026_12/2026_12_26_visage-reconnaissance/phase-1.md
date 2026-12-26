---
status: pending
---

# Instruction: Mesurer et choisir le modèle

## Architecture projection

```txt
.
├── bancs/visage/
│   ├── README.md                 ✅ mode d'emploi, consentement, résultats
│   ├── modeles.py                ✅ télécharge et vérifie les fichiers par leur empreinte SHA-256
│   ├── moteurs.py                ✅ SFace et AuraFace derrière la même fonction
│   ├── mesures.py                ✅ taux d'erreur selon le seuil
│   └── comparer.py               ✅ lance la comparaison
├── tests/bancs/test_visage.py    ✅ calculs vérifiés à la main
└── DECISIONS.md                  ✏️ modèle et seuil retenus
```

## User Journey

```mermaid
flowchart TD
  A[Paires publiques] --> C[Ressemblance de chaque paire]
  B[Photos de volontaires, avec leur accord] --> C
  C --> D[Même personne refusée, autre personne acceptée]
  D --> E{Barres atteintes ?}
  E -->|oui| F[Modèle et seuil retenus]
  E -->|non| G[Usage limité ou autre modèle]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    Préparer des ressemblances connues => résultats calculés à la main: 5: system
  section Happy path
    Lancer la mesure => mêmes taux que le calcul à la main: 5: cli
  section Edge case - modèle modifié
    Fichier dont l'empreinte est fausse => lancer la mesure => refus: 1: cli
  section Edge case - photo sans visage
    Aucun visage trouvé => lancer la mesure => comptée comme un échec, jamais ignorée: 1: cli
```

## Tasks to do

### `1)` Mesurer les deux modèles

> Savoir combien de fois ils se trompent, et sur qui.

1. Utiliser des paires publiques (LFW) après avoir vérifié leurs conditions d'usage, pour la mesure seulement.
2. Ajouter les photos de volontaires quand elles existent : 20 personnes et 5 photos chacune pour un premier avis, gardées dans `donnees-privees/`.
3. Donner les résultats séparés pour les deux groupes, avec leur marge d'incertitude.
4. Mesurer aussi durée, mémoire et taille.

### `2)` Choisir

> Barres proposées, à valider avant la mesure.

| Mesure | Barre |
|---|---|
| Autre personne acceptée | 1 sur 1 000 au plus |
| Même personne refusée | 5 % au plus |

1. Retenir le modèle qui passe les barres. À égalité : le plus léger.
2. Rechercher et noter l'origine des données d'entraînement de SFace.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Chaque taux est donné avec le nombre de paires et sa marge, sans résultat annoncé pour les visages africains tant qu'ils ne sont pas mesurés |
| 2 | Le modèle, le seuil et les limites sont écrits dans une décision |
