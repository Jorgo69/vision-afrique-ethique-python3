---
status: pending
---

# Instruction: Base de données et journal en ajout seul

## Architecture projection

```txt
.
├── cahier/stockage/
│   ├── README.md                 ✅ rôle et inventaire
│   ├── base.py                   ✅ connexion et réglages SQLite
│   ├── tables.py                 ✅ cahiers, pages, écritures
│   ├── conversion.py             ✅ domaine vers JSON et retour, sans perte
│   └── journal.py                ✅ ajoute et relit les écritures, vérifie les empreintes
├── migrations/                   ✅ Alembic, première version des tables
├── app.py                        ✏️ prépare la base au démarrage
├── core/config.py                ✏️ BASE_DONNEES
├── requirements.txt              ✏️ sqlalchemy, alembic
├── Dockerfile                    ✏️ dossier des données, à garder dans un volume
├── .gitignore                    ✏️ fichiers de base
└── tests/cahier/
    ├── test_conversion.py        ✅ aller-retour par propriétés
    └── test_stockage.py          ✅ ajout seul, falsifications, coupure
```

## User Journey

```mermaid
flowchart TD
  A[Page validée] --> B[Écritures et empreintes calculées]
  B --> C[Une seule transaction]
  C -->|réussite| D[Tout est enregistré]
  C -->|coupure| E[Rien n'est enregistré]
  D --> F[Relecture : numéros, règles et empreintes vérifiés]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    Créer une base vide dans un dossier temporaire => tables prêtes: 5: system
  section Happy path
    Enregistrer puis relire un journal => journal identique: 5: system
  section Edge case - modification directe
    UPDATE, DELETE ou INSERT OR REPLACE => exécuter la commande => refus de la base: 1: system
  section Edge case - blocage retiré
    Montant changé après suppression du blocage => relire => falsification signalée: 1: system
  section Edge case - coupure
    Erreur au milieu d'une page => relire => aucune ligne de la page: 1: system
```

## Tasks to do

### `1)` Convertir sans rien perdre

> Absent, illisible et zéro doivent rester trois choses différentes.

1. Écrire chaque type du domaine en JSON et le relire, montants et quantités en entiers.
2. Garder la version du format dans chaque écriture.

### `2)` Enregistrer en ajout seul

> La règle M-06 doit tenir même si le code se trompe.

1. Bloquer UPDATE et DELETE, ainsi que tout numéro déjà pris ou sauté. Sans ce second blocage, `INSERT OR REPLACE` passe (vérifié le 26/12/2026).
2. Lier chaque écriture à la précédente par HMAC.
3. Permettre une seule suppression : le cahier entier, à la demande de son propriétaire.

### `3)` Préparer l'usage réel

1. Créer ou mettre à jour les tables au démarrage.
2. Garder la base hors de git et dans un volume Docker, et documenter la sauvegarde.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Toute ligne créée par Hypothesis est identique après un aller-retour |
| 2 | Aucune commande SQL ne modifie une écriture sans être refusée ou détectée à la relecture |
| 3 | Les écritures sont toujours là après un redémarrage de l'API et du conteneur |
