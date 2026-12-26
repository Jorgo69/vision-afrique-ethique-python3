---
objective: "Le cœur métier du cahier applique les règles M-01 à M-12, sans OCR, web ni base de données, et aucun contre-exemple n'est trouvé sur ses calculs."
status: in-progress
---

# Plan: T-03 Cœur métier du cahier

## Overview

| Field      | Value |
| ---------- | ----- |
| **Goal**   | Décider ce qui est cohérent, à vérifier ou validé dans une page de cahier |
| **Source** | `TASKS.md` (T-03), `docs/metier/cahier.md` |

## Phases

| #   | Phase | File |
| --- | ----- | ---- |
| 1   | Montants et quantités exacts | [`phase-1.md`](./phase-1.md) |
| 2   | Lignes et règles de cohérence | [`phase-2.md`](./phase-2.md) |
| 3   | Page, validation humaine et journal | [`phase-3.md`](./phase-3.md) |

## Decisions

| Decision | Why |
| -------- | --- |
| Dossier `cahier/domaine/` qui n'importe que la bibliothèque standard | Le métier se teste en quelques secondes et survit à un changement d'OCR, de web ou de base |
| Quantités en millièmes entiers (D-016) | 2,5 kg reste exact, et les outils de vérification raisonnent bien sur des entiers |
| Une incohérence est un résultat, pas une exception | Le commerçant doit voir toutes les raisons d'un coup, puis décider |
| La date du jour est toujours fournie en paramètre | Résultats reproductibles, aucune horloge cachée |
