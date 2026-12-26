---
status: done
---

# Instruction: Images et fichiers piégés

## Architecture projection

```txt
.
├── app.py                      ✏️ branche la limite de taille
├── core/errors.py              ✏️ IMAGE_DIMENSIONS_TOO_LARGE
├── services/
│   ├── controle_image.py       ✅ vrai format, dimensions et passes sans ouvrir l'image
│   ├── copie_propre.py         ✅ copie sans métadonnées, réduite si demandé
│   ├── taille_requete.py       ✅ coupe un envoi trop gros pendant la réception
│   └── README.md               ✏️ inventaire
├── api/endpoints/face.py       ✏️ contrôle dans validate_image
└── tests/
    ├── pieges.py               ✅ fabrique les fichiers piégés
    ├── test_envois_pieges.py   ✅ images géantes, faux types, envois énormes
    ├── test_copie_propre.py    ✅ métadonnées, sens, réduction, octets quelconques
    ├── fixtures/pieges/        ✅ trois petits fichiers piégés pour hurl
    └── http/attaques.hurl      ✏️ mêmes attaques sur l'API réelle
```

## User Journey

```mermaid
flowchart TD
  A[Envoi] --> B{Plus de 11 Mo reçus ?}
  B -->|oui| X[Refus, réception arrêtée]
  B -->|non| C{Vrai JPEG, PNG ou WebP ?}
  C -->|non| Y[Refus]
  C -->|oui| D{50 Mpx au plus ?}
  D -->|non| Z[Refus sans ouvrir]
  D -->|oui| N[Copie propre : pixels seulement, dans le bon sens]
  N --> E[Analyse]
```

## Tasks to do

### `1)` Arrêter les envois énormes en route

> Aujourd'hui 200 Mo sont reçus en entier et chargés en mémoire avant le refus.

1. Refuser dès l'annonce de la taille, et compter aussi les octets reçus, car l'annonce peut manquer ou mentir.
2. Garder la réponse actuelle : 400 `IMAGE_TOO_LARGE`.

### `2)` Contrôler l'image sans l'ouvrir

> Un PNG de 0,14 Mo prend 880 Mo une fois ouvert.

1. Lire le vrai format et les dimensions dans l'en-tête.
2. Format réel autre que JPEG, PNG ou WebP : 400 `INVALID_IMAGE_FORMAT`.
3. Plus de 50 Mpx : 400 `IMAGE_DIMENSIONS_TOO_LARGE`, avec un message qui dit quoi faire.

### `3)` Fabriquer une copie propre

> Ne garder que ce qui se voit : les métadonnées peuvent contenir la position GPS du commerçant.

1. Ignorer le nom et le type annoncés quand le vrai format est accepté : un PNG nommé `.jpg` passe.
2. Remettre l'image dans le bon sens, puis la réécrire à partir de ses pixels.
3. Supprimer EXIF, GPS, commentaires, profils et octets ajoutés après l'image.
4. Mesurer l'effet sur l'analyse du visage avant de l'y brancher : une réécriture avec perte change l'empreinte, et `/face/match` exige l'égalité exacte (E-001). Dans ce cas, réécrire sans perte.
5. Prévue aussi pour la photo du cahier en T-05, seule copie qui sera gardée.

### `4)` Réduire au maximum sans perte utile

> Moins de place et d'envoi, tant que les montants restent lisibles.

Premier essai le 26/12/2026 avec PP-OCRv6 petit, sur 3 pages artificielles et 51 montants. Aucun montant inventé.

| Réglage | Taille par page | Montants lus |
|---|---|---|
| Original | 152 Ko | 47 |
| WebP 80 | 67 Ko | 43 |
| WebP 50 | 45 Ko | 48 |
| WebP 20 | 31 Ko | 46 |
| WebP 50, dimensions à 75 % | 35 Ko | 44 |
| WebP 50, dimensions à 50 % | 24 Ko | 45 |
| WebP 50, dimensions à 35 % | 16 Ko | 43 |

Les écarts ne suivent pas la compression (WebP 80 fait moins bien que WebP 20) : 51 montants ne suffisent pas pour choisir.

1. Écrire la réduction avec une qualité et une dimension maximale réglables.
2. Départ prudent : WebP 50, dimensions gardées. À ajuster avec les vraies photos (T-02).
3. L'OCR lit l'image d'origine nettoyée. Seule la photo gardée est réduite.

## Test acceptance criteria

| Task | Acceptance criteria |
| ---- | ------------------- |
| 1 | Un envoi de 200 Mo, avec ou sans taille annoncée, est refusé en ayant lu 11 Mo environ |
| 2 | L'image piégée est refusée sans appel au décodeur, une photo de 50 Mpx passe, un GIF renommé en JPEG est refusé |
| 3 | Une photo avec GPS et un script ajouté à la fin en ressort sans l'un ni l'autre, avec les mêmes pixels et dans le bon sens |
| 4 | La copie réduite est plus légère que l'originale, et le réglage retenu est noté avec sa mesure |

## Écarts avec le plan

- **Ajout** : limite de passes et de blocs (E-014), car la limite de dimensions ne suffit pas.
- **Copie propre non branchée sur le visage** : mesurée, sans effet sur l'empreinte mais inutile et lente (D-035).
- **Fichier séparé** `copie_propre.py` : contrôler et réécrire sont deux rôles différents.
