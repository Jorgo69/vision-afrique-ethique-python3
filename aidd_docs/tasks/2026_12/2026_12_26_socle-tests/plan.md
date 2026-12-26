---
objective: "La suite de tests, le typage strict et les tests HTTP sont verts, et le défaut de /face/match est documenté par un test, sans changement de comportement de l'API."
status: in-progress
---

# Plan: T-01 Socle de tests et de typage

## Overview

| Field      | Value |
| ---------- | ----- |
| **Goal**   | Rendre l'existant vérifiable avant de construire le module cahier |
| **Source** | `TASKS.md` (T-01), `ERRORS.md` (E-001 à E-003) |

## Phases

| #   | Phase | File |
| --- | ----- | ---- |
| 1   | Tests réparés et défaut du match documenté | [`phase-1.md`](./phase-1.md) |
| 2   | Typage strict, ruff et couverture | [`phase-2.md`](./phase-2.md) |
| 3   | Tests HTTP hurl/curl et documentation honnête | [`phase-3.md`](./phase-3.md) |

## Decisions

| Decision | Why |
| -------- | --- |
| Le défaut du match est un test `xfail(strict=True)` | Il documente le bug sans bloquer la suite, et signale de lui-même le jour où le module visage le corrige |
| Tests sans modèle séparés des tests avec modèle | Une analyse de visage prend plus de 10 s sur ce PC chargé ; les tests rapides doivent pouvoir tourner seuls |
