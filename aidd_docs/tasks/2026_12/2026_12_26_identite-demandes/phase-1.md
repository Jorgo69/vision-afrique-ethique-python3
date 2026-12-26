---
status: pending
---

# Instruction: Numéro de demande et journaux propres

## Architecture projection

```txt
.
├── app.py                        ✏️ branche le suivi, réponse standard pour une panne inattendue
├── api/description.py            ✅ texte de présentation sorti de app.py (281 lignes, plafond 300)
├── core/
│   ├── logger.py                 ✏️ une ligne JSON avec le numéro de demande
│   └── errors.py                 ✏️ INTERNAL_ERROR
├── services/
│   ├── suivi.py                  ✅ crée le numéro, l'ajoute à la réponse, écrit la ligne de fin
│   ├── execution.py              ✏️ transmet le numéro au fil d'analyse
│   └── face_extractor.py         ✏️ âge et genre retirés des journaux
├── security.py                   ✏️ journal à la place de print
├── Dockerfile                    ✏️ --no-access-log
└── tests/
    ├── test_suivi.py             ✅ numéro partout, rien de personnel dans les journaux
    └── http/sante.hurl           ✏️ en-tête présent
```

## User Journey

```mermaid
flowchart TD
  A[Demande] --> B[Numéro unique créé]
  B --> C[Traitement, journaux avec ce numéro]
  C --> D[Réponse avec X-Request-ID]
  C --> E[Ligne de fin : route, statut, code d'erreur, durée]
```

## Test Scope

```mermaid
---
title: Test scope
---
journey
  section Setup
    Lancer l'API avec un faux modèle => API prête: 5: system
  section Happy path
    Envoyer deux demandes => deux numéros différents dans les réponses: 5: api
    Analyser une photo => les lignes du fil d'analyse portent le numéro de la demande: 5: api
  section Edge case - panne inattendue
    Erreur imprévue => envoyer une demande => 500 standard avec numéro, sans détail interne: 1: api
  section Edge case - numéro imposé
    X-Request-ID piégé => envoyer une demande => ignoré et absent des journaux: 1: api
```

## Tasks to do

### `1)` Donner un numéro à chaque demande

> Retrouver une demande précise à partir du numéro donné par un utilisateur.

1. Créer un UUID par demande, le renvoyer dans `X-Request-ID`, y compris sur les 4xx, 429 et 503.
2. Le transmettre au fil d'analyse : `run_in_executor` le perd (vérifié le 26/12/2026).
3. L'ajouter aux pannes 500 : elles contournent notre code et partent sans numéro (vérifié le 26/12/2026).

### `2)` Écrire des journaux utiles et sans donnée personnelle

> Aujourd'hui, ils contiennent l'âge et le genre estimés.

1. Une ligne JSON par demande : date, numéro, méthode, route, statut, code d'erreur, durée.
2. Écrire la route déclarée (`/face/extract`), jamais l'adresse web brute, qui peut contenir n'importe quoi.
3. Retirer l'âge et le genre, remplacer les `print` de `security.py`.
4. Couper le journal d'accès d'uvicorn, remplacé par cette ligne et qui écrit l'adresse réseau.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Chaque réponse, réussie, refusée ou en panne, porte un numéro différent, retrouvé dans les journaux de l'analyse |
| 2 | Après un parcours complet, les journaux ne contiennent ni âge, ni genre, ni token, ni empreinte, ni adresse réseau |
