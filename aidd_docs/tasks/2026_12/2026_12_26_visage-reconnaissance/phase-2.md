---
status: pending
---

# Instruction: Nouveau moteur de visage

## Architecture projection

```txt
.
├── services/
│   ├── modeles.py                ✅ fichiers de modèles vérifiés par SHA-256
│   ├── face_extractor.py         ✏️ YuNet et le modèle retenu, sans insightface
│   └── qualite_visage.py         ✅ visage unique, assez grand, assez net
├── api/endpoints/face.py         ✏️ /face/extract retirée, plus d'âge ni de genre
├── api/description.py            ✏️ présentation à jour
├── core/
│   ├── config.py                 ✏️ réglages du modèle
│   ├── errors.py                 ✏️ plusieurs visages, visage trop petit ou flou
│   └── models.py                 ✏️ réponses sans âge ni genre
├── requirements.txt              ✏️ insightface retiré
├── Dockerfile                    ✏️ modèles inclus à la construction
└── tests/
    ├── test_moteur_visage.py     ✅ détection, qualité, variations d'une photo
    ├── test_extraction.py        ❌ route retirée, cas utiles déplacés
    └── http/                     ✏️ parcours sans /face/extract
```

## User Journey

```mermaid
flowchart TD
  A[Photo contrôlée] --> B{Un seul visage ?}
  B -->|aucun ou plusieurs| X[Refus, avec la raison]
  B -->|oui| C{Assez grand et net ?}
  C -->|non| Y[Refus, avec un conseil]
  C -->|oui| D[Empreinte du visage]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    Lancer l'API avec le nouveau modèle => API prête: 5: system
  section Happy path
    Envoyer une photo nette => empreinte calculée: 5: api
  section Edge case - deux visages
    Photo de groupe => l'envoyer => refus « plusieurs visages »: 1: api
  section Edge case - visage flou
    Photo floutée => l'envoyer => refus avec un conseil: 1: api
  section Edge case - modèle absent ou modifié
    Fichier abîmé => démarrer => refus clair, sans téléchargement caché: 1: system
```

## Tasks to do

### `1)` Remplacer le modèle

> Plus aucun fichier interdit en usage commercial.

1. Brancher YuNet et le modèle retenu, et retirer `insightface`.
2. Inclure les modèles dans l'image Docker : aucun téléchargement à la première demande.

### `2)` Refuser les photos trompeuses ou inutilisables

> Aujourd'hui, le premier visage trouvé est pris, même s'il y en a dix.

1. Refuser plusieurs visages, ou un visage trop petit ou trop flou.
2. Régler ces limites avec la mesure de la phase 1.

### `3)` Retirer l'âge, le genre et `/face/extract`

1. Mettre à jour réponses, documentation et tests, et noter la rupture.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | L'API et l'image Docker fonctionnent sans réseau et sans fichier de `buffalo_l` |
| 2 | Chaque refus dit pourquoi et quoi faire |
| 3 | Aucune réponse ne contient âge, genre ou empreinte brute |
