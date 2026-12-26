---
status: pending
---

# Instruction: Suivi du parcours

## Architecture projection

```txt
.
├── parcours/
│   ├── README.md                 ✅ rôle, données gardées et durée
│   ├── evenements.py             ✅ liste fermée des étapes
│   ├── stockage.py               ✅ enregistre et efface après 90 jours
│   └── rapport.py                ✅ où les utilisateurs s'arrêtent
├── migrations/                   ✏️ table des événements
├── api/endpoints/parcours.py     ✅ POST /parcours, pour les écrans de l'application
├── api/endpoints/pages.py        ✏️ note les étapes connues de l'API
├── app.py                        ✏️ branche la route
├── core/config.py                ✏️ PARCOURS_JOURS
├── docs/api/API.md               ✏️ étapes et consentement
└── tests/test_parcours.py        ✅ enchaînement, vie privée, effacement
```

## User Journey

```mermaid
flowchart TD
  A[Étape vue par l'API] --> C[Appareil, étape, résultat, heure]
  B[Écran signalé par l'application] --> C
  C --> D[Rapport : combien passent chaque étape, où ils s'arrêtent]
  C --> E[Effacé après 90 jours]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    Simuler trois appareils à des étapes différentes => événements enregistrés: 5: api
  section Happy path
    Lancer le rapport => étape d'abandon de chacun comptée: 5: cli
  section Edge case - étape inconnue
    Texte libre => envoyer à POST /parcours => refus: 1: api
  section Edge case - suivi refusé
    Appareil sans accord => utiliser le cahier => aucun événement gardé: 1: api
```

## Tasks to do

### `1)` Noter les étapes

> Savoir où les gens s'arrêtent, sans savoir ce qu'ils vendent.

1. Accepter seulement des étapes d'une liste fermée, jamais de texte libre.
2. Garder la forme courte de l'appareil, l'étape, le résultat, la durée et l'heure. Ni cahier, ni nom, ni montant.
3. N'enregistrer que si l'application envoie l'accord de l'utilisateur.

### `2)` Lire les parcours

1. Fournir un rapport en ligne de commande, sans route publique.
2. Effacer après 90 jours.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Aucun événement ne permet de retrouver un client, un montant ou un cahier, et une panne du suivi ne bloque jamais une vente |
| 2 | Le rapport donne le nombre d'appareils par étape, la dernière étape avant l'abandon et le délai entre deux étapes |
