---
status: pending
---

# Instruction: Le défi : ordres au hasard et sens de la tête

## Architecture projection

```txt
.
├── services/
│   ├── defi.py                   ✅ crée, signe et vérifie un défi à usage unique
│   ├── pose.py                   ✅ de face, à gauche ou à droite, d'après les points de YuNet
│   └── README.md                 ✏️ inventaire
├── core/errors.py                ✏️ défi invalide, expiré ou déjà utilisé
├── bancs/visage/
│   ├── pose.py                   ✅ mesure du sens de la tête, vraies têtes et photos plates
│   └── README.md                 ✏️ résultats
├── DECISIONS.md                  ✏️ limites de sens retenues
└── tests/
    ├── test_defi.py              ✅ signature, durée, usage unique
    └── test_pose.py              ✅ sens de la tête, photo plate pivotée
```

## User Journey

```mermaid
flowchart TD
  A[Demande de défi] --> B[Ordres au hasard, signés, 90 secondes]
  B --> C[Exemple : face, droite, face, gauche]
  C --> D[Une photo par ordre]
  D --> E{Sens de la tête conforme ?}
  E -->|oui| F[Étape réussie]
  E -->|non| G[Étape à refaire, avec un conseil]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    Préparer des positions connues des yeux, du nez et de la bouche => sens attendu connu: 5: system
  section Happy path
    Lire le sens de chaque photo => face, gauche ou droite: 5: system
    Créer puis vérifier un défi => accepté une fois: 5: system
  section Edge case - photo plate pivotée
    Même photo inclinée comme une feuille => lire le sens => jamais « tournée »: 1: system
  section Edge case - défi falsifié ou réutilisé
    Un caractère changé, 91 secondes, ou deuxième usage => vérifier => refus: 1: system
```

## Tasks to do

### `1)` Lire le sens de la tête

> Séparer une vraie tête tournée d'une feuille qu'on incline.

1. Mesurer le décalage du nez par rapport à l'axe qui va des yeux à la bouche. Cette mesure ne dépend ni de la taille ni de l'inclinaison de la photo.
2. Fixer les limites avec LFW et des photos plates simulées, choisies sur une moitié des personnes et vérifiées sur l'autre.
3. Entre « de face » et « tourné », laisser une zone refusée : mieux vaut redemander que deviner.

### `2)` Créer le défi

> Une réponse préparée à l'avance ne doit pas marcher.

1. Tirer 4 ordres au hasard : le premier de face, jamais deux fois le même de suite.
2. Signer avec une clé tirée de `VISION_SECRET_PART1`, comme les numéros d'appareil.
3. Refuser un défi expiré, modifié ou déjà utilisé. La liste des défis utilisés a une taille limitée et se vide toute seule.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Moins de 1 photo plate simulée sur 100 est lue comme tournée, et le taux de vraies têtes tournées bien lues est écrit |
| 2 | Un défi sert une seule fois, même si deux demandes arrivent en même temps |
