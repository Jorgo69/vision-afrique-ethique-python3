---
status: pending
---

# Instruction: Empreinte chiffrée et comparaison par ressemblance

## Architecture projection

```txt
.
├── security.py                   ✏️ chiffre et compare, à la place du hachage
├── api/endpoints/face.py         ✏️ /tokenize et /match
├── core/
│   ├── config.py                 ✏️ clé de chiffrement et seuil
│   └── models.py                 ✏️ description du token
├── requirements.txt              ✏️ cryptography à la place d'argon2-cffi
├── .env.example                  ✏️ nouvelle clé
├── README.md, docs/api/API.md    ✏️ « irréversible » retiré, consentement et loi
└── tests/
    ├── test_security.py          ✏️ chiffrement, falsification, changement de clé
    ├── test_matching.py          ✏️ même personne, autre personne, E-001 en réussite
    └── http/visage.hurl          ✏️ parcours avec deux photos différentes
```

## User Journey

```mermaid
flowchart TD
  A[Première photo] --> B[Token : empreinte chiffrée]
  B --> C[Gardé par l'application]
  C --> D[Nouvelle photo et token]
  D --> E{Token intact et du même modèle ?}
  E -->|non| X[Refus]
  E -->|oui| F{Ressemblance au-dessus du seuil ?}
  F -->|oui| G[Même personne]
  F -->|non| H[Autre personne]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    Créer le token d'une photo => token reçu: 5: api
  section Happy path
    Envoyer une autre photo de la même personne => reconnue: 5: api
    Envoyer la photo d'une autre personne => refusée: 5: api
  section Edge case - token modifié
    Un caractère changé => comparer => refus, sans calcul de visage: 1: api
  section Edge case - changement de clé
    Token créé avec l'ancienne clé => comparer => accepté tant qu'elle est déclarée: 1: api
```

## Tasks to do

### `1)` Chiffrer l'empreinte

> Un token volé ne doit rien révéler sans la clé du serveur.

1. Chiffrer avec AES-256-GCM, qui détecte aussi toute modification.
2. Écrire dans le token la version, le modèle et le numéro de clé, pour pouvoir en changer.
3. Utiliser une clé réservée à cet usage, obligatoire au démarrage comme les secrets actuels.

### `2)` Comparer par ressemblance

> C'est la correction de E-001.

1. Comparer avec le seuil retenu en phase 1.
2. Répondre oui ou non, sans donner la ressemblance exacte : elle aiderait à fabriquer un faux visage.

### `3)` Dire la vérité dans la documentation

1. Retirer « irréversible », donner les taux mesurés et leurs limites.
2. Prévenir : sans preuve de vie, une photo imprimée passe. Ne pas l'utiliser seule pour un paiement ou un accès.
3. Citer le consentement explicite et l'autorisation demandés par la loi béninoise, à confirmer avec un juriste avant la mise en ligne.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Un token modifié, coupé ou créé avec une autre clé est refusé, et deux tokens de la même photo sont différents |
| 2 | La photo recompressée, éclaircie ou recadrée est reconnue, le test de E-001 réussit sans marqueur d'échec, et une autre personne est refusée |
| 3 | Aucune promesse du README ne dépasse ce qui est mesuré |
