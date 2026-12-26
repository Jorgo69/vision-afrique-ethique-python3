---
objective: "face.py passe sous 300 lignes, une seule fonction traduit les erreurs d'analyse, BLE001 est actif, et aucune réponse de l'API ne change."
status: implemented
---

# Plan: T-07 Regrouper les erreurs des routes visage

## Overview

| Field      | Value |
| ---------- | ----- |
| **Goal**   | Corriger une erreur d'analyse à un seul endroit au lieu de trois |
| **Source** | `TASKS.md` (T-07) |

## Phases

| #   | Phase | File |
| --- | ----- | ---- |
| 1   | Figer les réponses encore non testées | [`phase-1.md`](./phase-1.md) |
| 2   | Regrouper et activer BLE001 | [`phase-2.md`](./phase-2.md) |

## Decisions

| Decision | Why |
| -------- | --- |
| Tests d'abord, sur le code actuel | 13 lignes de `face.py` ne sont exécutées par aucun test rapide : les déplacer sans filet serait risqué |
| La fonction commune reste dans `face.py` | Sans les répétitions, le fichier descend vers 250 lignes : un fichier de plus n'apporterait rien |
| T-10 livrée avant, dans sa propre branche | C'est un correctif de sécurité, pas une réorganisation, et il touche aussi `verify_token` |
