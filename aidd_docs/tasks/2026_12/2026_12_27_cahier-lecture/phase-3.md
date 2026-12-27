---
status: done
---

# Instruction: De la photo au brouillon

## Architecture projection

```txt
.
├── cahier/lecture/{moteur,photo}.py    ✅ OCR, netteté, lumière
├── cahier/stockage/photos.py           ✅ empreinte des fichiers déjà reçus
├── api/endpoints/photos.py             ✅ POST /cahiers/{id}/photos
├── migrations/versions/0005_photos.py  ✅
├── services/{modeles,taille_requete}.py ✏️ modèles OCR, taille des photos
└── Dockerfile                          ✏️ modèles OCR inclus
```

## User Journey

```mermaid
flowchart TD
  A[Photo] --> B[Contrôle et copie propre]
  B --> C[Lecture]
  C --> D[Brouillon à confirmer]
  B --> E[Photo oubliée]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Happy path
    Photo => brouillon à confirmer => corriger => valider: 5: api
  section Edge case - même photo
    Renvoyer le fichier => 409: 1: api
  section Edge case - photo vide
    Mur blanc => refus avec conseil: 1: api
```

## Tasks to do

1. Lire la photo hors de la boucle, avec la même file que les visages.
2. Refuser le même fichier deux fois (F-01), et rendre la même réponse à un renvoi.
3. Dire quand la photo est floue, sombre ou illisible.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | `/health` répond pendant une lecture |
| 2 | Même fichier : 409 ; même demande renvoyée : même brouillon |
| 3 | Une photo sans texte est refusée avec un conseil |
