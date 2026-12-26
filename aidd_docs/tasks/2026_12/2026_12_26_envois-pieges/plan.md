---
objective: "Un envoi piégé ou massif est refusé avant de coûter de la mémoire ou du calcul, et les dépendances web n'ont plus de faille connue corrigeable."
status: implemented
---

# Plan: T-11 Bloquer les envois piégés et massifs

## Overview

| Field      | Value |
| ---------- | ----- |
| **Goal**   | Protéger l'API avant d'y brancher le cahier |
| **Source** | `docs/metier/cahier.md` (F-06, F-08), `ERRORS.md` (E-005, E-010 à E-012) |

## Phases

| #   | Phase | File |
| --- | ----- | ---- |
| 1   | Dépendances web à jour | [`phase-1.md`](./phase-1.md) |
| 2   | Images et fichiers piégés | [`phase-2.md`](./phase-2.md) |
| 3   | Envois massifs | [`phase-3.md`](./phase-3.md) |

## Decisions

| Decision | Why |
| -------- | --- |
| T-11 séparée de T-06 | Ces protections servent à toutes les routes et n'attendent pas les photos. F-01, F-02, F-03, F-05 et F-07 ont besoin du stockage et de l'export de T-05 |
| Dépendances d'abord | Les phases 2 et 3 s'appuient sur la lecture des formulaires, là où se trouvent les failles connues |
| Image limitée à 50 millions de pixels | Une photo de téléphone de 50 Mpx passe, pour 351 Mo de mémoire mesurés. Au-delà, refus |
| Dimensions lues par Pillow, limité à JPEG, PNG et WebP | Il lit l'en-tête sans ouvrir l'image. Limiter les formats écarte ses failles sur les autres |
| Nettoyer plutôt que refuser quand c'est sans danger | Demande du 26/12/2026 : l'API réécrit l'image à partir de ses pixels, sans métadonnées ni contenu ajouté. Une image géante reste refusée, car l'ouvrir est justement le danger |
| `limits` (MIT) pour le débit, compteurs en mémoire | Bibliothèque existante, un seul serveur : Redis serait un service de plus à installer |
| Adresse réseau de l'appelant, sans croire `X-Forwarded-For` | Cet en-tête s'invente. Limite par compte quand les comptes existeront (F-07) |
