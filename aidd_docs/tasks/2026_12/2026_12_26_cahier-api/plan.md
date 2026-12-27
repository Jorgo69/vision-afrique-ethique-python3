---
objective: "Un commerçant saisit, corrige, valide et exporte son cahier par l'API, sans vente en double, sans modification cachée et sans accès au cahier d'un autre."
status: in-progress
---

# Plan: T-05 API du cahier, sans la lecture de photo

## Overview

| Field      | Value |
| ---------- | ----- |
| **Goal**   | Enregistrer le cahier et le rendre utilisable en saisie manuelle, avant l'OCR |
| **Source** | `docs/metier/cahier.md`, `DECISIONS.md` (D-037), `TASKS.md` (T-05) |

## Phases

| #   | Phase | File |
| --- | ----- | ---- |
| 1   | Base de données et journal en ajout seul | [`phase-1.md`](./phase-1.md) |
| 2   | Accès au cahier et envois sans doublon | [`phase-2.md`](./phase-2.md) |
| 3   | Saisie, validation, corrections, dettes et export | [`phase-3.md`](./phase-3.md) |
| 4   | Suivi du parcours | [`phase-4.md`](./phase-4.md) |

## Decisions

| Decision | Why |
| -------- | --- |
| Commencer par la saisie manuelle | Tout le parcours devient testable sans photo. L'OCR (T-04) remplira plus tard le même brouillon |
| SQLite, avec SQLAlchemy et Alembic (MIT) | Gratuit, dans un simple fichier, sans service à installer. SQLAlchemy permet de passer à PostgreSQL quand il faudra plusieurs serveurs, en réécrivant les blocages propres à SQLite |
| Le domaine reste le seul juge | La base garde les écritures. Le journal est reconstruit et revérifié par `cahier/domaine` à chaque lecture : 0,4 s pour 20 000 lignes, mesuré le 26/12/2026 |
| Clé d'accès par cahier, sans compte pour l'instant | Un compte par téléphone demande des SMS, donc de payer. La clé suffit pour F-07 et pourra être rattachée à un compte plus tard. Un code de secours, noté sur papier, permet d'en obtenir une nouvelle et bloque l'ancienne |
| Chaque écriture porte l'empreinte de la précédente | La base bloque les modifications, mais une personne qui a accès au fichier peut retirer ce blocage. L'empreinte révèle alors la modification (F-03) |
| Une clé d'idempotence est gardée 30 jours | Un téléphone peut rester longtemps sans réseau, puis renvoyer une vente ancienne |
