---
objective: "Chaque demande est identifiable et chaque appareil a ses propres limites, donc deux personnes derrière la même adresse ne se gênent plus."
status: in-progress
---

# Plan: T-12 Identifier la demande et l'appareil

## Overview

| Field      | Value |
| ---------- | ----- |
| **Goal**   | Reconnaître l'appareil et la demande au lieu de la seule adresse |
| **Source** | `DECISIONS.md` (D-036, D-037), `TASKS.md` (T-12) |

## Phases

| #   | Phase | File |
| --- | ----- | ---- |
| 1   | Numéro de demande et journaux propres | [`phase-1.md`](./phase-1.md) |
| 2   | Numéro d'appareil signé | [`phase-2.md`](./phase-2.md) |
| 3   | Limites par appareil | [`phase-3.md`](./phase-3.md) |

## Decisions

| Decision | Why |
| -------- | --- |
| L'API crée toujours le `X-Request-ID`, sans reprendre celui de l'appelant | Un appelant pourrait réutiliser le numéro d'un autre, ou écrire du faux texte dans les journaux |
| Appareil signé avec HMAC-SHA256, de la bibliothèque standard Python | Rien à installer ni à stocker : l'API vérifie la signature par calcul. Clé tirée de `VISION_SECRET_PART1`, car une partie de l'autre secret est lisible dans les tokens (E-006) |
| Numéro absent : règle actuelle par adresse. Numéro faux : refus 401 | L'application sait ainsi qu'elle doit en demander un nouveau, et inventer un numéro n'apporte rien |
| Le numéro d'appareil limite, il n'autorise rien | Il peut être copié. L'accès au cahier d'un commerçant demandera un compte (F-07) |
| Les journaux gardent une forme courte de l'appareil, sans adresse réseau | De quoi suivre un parcours, sans pouvoir se faire passer pour l'appareil si un journal fuit |
