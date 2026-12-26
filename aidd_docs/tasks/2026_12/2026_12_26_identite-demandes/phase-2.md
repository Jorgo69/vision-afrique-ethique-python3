---
status: pending
---

# Instruction: Numéro d'appareil signé

## Architecture projection

```txt
.
├── api/endpoints/appareil.py     ✅ POST /appareils
├── app.py                        ✏️ branche la route
├── core/
│   ├── errors.py                 ✏️ INVALID_DEVICE_ID
│   └── models.py                 ✏️ réponse de création
├── services/
│   ├── appareil.py               ✅ crée, signe et vérifie un numéro
│   └── suivi.py                  ✏️ forme courte de l'appareil dans les journaux
├── tests/
│   ├── test_appareil.py          ✅ signature, falsifications
│   └── http/appareil.hurl        ✅ parcours réel
└── docs/api/API.md               ✏️ mode d'emploi pour l'application
```

## User Journey

```mermaid
flowchart TD
  A[Premier lancement de l'application] --> B[POST /appareils]
  B --> C[Numéro signé, gardé par l'application]
  C --> D[Envoyé dans X-Device-ID à chaque demande]
  D --> E{Signature juste ?}
  E -->|oui| F[Traitement]
  E -->|non| G[401 : demander un nouveau numéro]
  G --> B
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    Lancer l'API => API prête: 5: system
  section Happy path
    Demander un numéro => numéro signé reçu: 5: api
    Envoyer une photo avec ce numéro => réponse normale: 5: api
  section Edge case - numéro inventé
    Numéro modifié d'un caractère => envoyer une photo => 401 avant lecture du contenu: 1: api
  section Edge case - sans numéro
    En-tête absent => envoyer une photo => réponse normale, règle par adresse: 1: api
```

## Tasks to do

### `1)` Créer et vérifier un numéro

> Un numéro que seule l'API peut fabriquer.

1. 16 octets au hasard et une signature HMAC. Aucune information sur le téléphone.
2. Comparer les signatures à temps constant, et contrôler la forme avant tout calcul.
3. Numéro faux : 401 `INVALID_DEVICE_ID`, avant de lire le contenu.

### `2)` Suivre un appareil dans les journaux

> Première brique du suivi de parcours : voir l'enchaînement des appels et le dernier avant l'abandon.

1. Écrire une forme courte et non réutilisable du numéro.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Un numéro créé par l'API est accepté, même après redémarrage. Modifié, tronqué, vide ou inventé, il reçoit 401 |
| 2 | Les appels d'un même appareil se retrouvent ensemble, et la valeur des journaux est refusée si on l'envoie à l'API |
