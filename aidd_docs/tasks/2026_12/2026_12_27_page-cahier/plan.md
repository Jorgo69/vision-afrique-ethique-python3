---
objective: "Un commerçant tient son cahier depuis son téléphone, sans rien installer et sans aide."
status: implemented
---

# Plan: T-15 page du cahier

## Overview

| Field      | Value |
| ---------- | ----- |
| **Goal**   | Ouvrir, photographier ou saisir, corriger, valider, lire ses dettes, exporter |
| **Source** | `docs/metier/cahier.md`, `docs/api/API.md` |

## Écrans

```txt
Accueil sans cahier : [Créer] [Retrouver avec mon code]
Code de secours     : code en grand, case « je l'ai noté »
Accueil             : [Photographier] [Écrire à la main]  pages en attente
Page                : texte lu, une carte par ligne, constats à accepter, [Vérifier] [Valider]
Dettes | Journal | Réglages
```

## Decisions

| Decision | Why |
| -------- | --- |
| Servie par l'API, sous `/application/` | Même adresse : aucun réglage CORS, donc aucun autre site ne peut appeler l'API avec la clé |
| Sans bibliothèque ni étape de construction | Rien à installer ni à payer, page légère sur un réseau lent |
| La clé reste dans le téléphone | L'API ne sait pas la redonner. Le code de secours couvre la perte |
| Chaque action garde son `Idempotency-Key` jusqu'à la réponse | Une coupure ne compte pas la vente deux fois |

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Parcours complet dans un navigateur, de la création à l'export |
| 2 | Réseau coupé pendant une action, puis nouvel essai : une seule écriture |
| 3 | Un nom contenant du HTML s'affiche comme du texte |
