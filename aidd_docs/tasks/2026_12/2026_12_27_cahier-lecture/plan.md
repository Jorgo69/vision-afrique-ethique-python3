---
objective: "Une photo de page devient un brouillon à confirmer, sans montant accepté en silence, sans photo gardée et sans page comptée deux fois."
status: implemented
---

# Plan: T-04 lecture de la photo et T-06 doublons

## Overview

| Field      | Value |
| ---------- | ----- |
| **Goal**   | Remplir le brouillon de T-05 à partir d'une photo |
| **Source** | `docs/metier/cahier.md`, `DECISIONS.md` (D-007, D-028 à D-030), `TASKS.md` (T-04, T-06) |

## Phases

| #   | Phase | File |
| --- | ----- | ---- |
| 1   | Du texte lu aux lignes du cahier | [`phase-1.md`](./phase-1.md) |
| 2   | Doublons et noms déjà connus | [`phase-2.md`](./phase-2.md) |
| 3   | De la photo au brouillon | [`phase-3.md`](./phase-3.md) |

## Decisions

| Decision | Why |
| -------- | --- |
| Construire avant la mesure de T-02 | Demande de Jorgo du 27/12/2026. Règle la plus prudente de D-029 : chaque montant est confirmé par le commerçant |
| PP-OCRv6 petit | Le meilleur des essais, et le seul sans montant inventé. Un autre moteur peut le remplacer dans un seul fichier |
| La photo n'est jamais gardée | Elle contient des noms et des dettes, et le commerçant l'a déjà. Seul le texte lu reste, jusqu'à la validation |
| Doublons par le contenu, pas par l'image | Deux pages d'un même cahier se ressemblent en image. Le contenu repère aussi une page saisie deux fois à la main |
| Un champ non compris est illisible, jamais deviné | Principe du module cahier |
