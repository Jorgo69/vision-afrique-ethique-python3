<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 11:45
 * @ Description: Plan, tâches et progression
 */
-->

# Tâches et progression

Statuts : `À faire`, `En cours`, `Fait`, `Bloqué`, `Abandonné` (avec la raison). Une tâche abandonnée reste dans la liste.

## Socle et module 1 : cahier vers données

| N° | Branche | Contenu | Terminé quand | Statut |
|---|---|---|---|---|
| T-00 | `docs/suivi-projet` | Branches, registre, métier, tâches | Relu et validé | Fait |
| T-01 | `fix/socle-tests` | Réparer la suite actuelle, ajouter mypy strict, ruff, couverture ; montrer le défaut de `/match` par un test | Suite verte, défaut du match documenté par un test | Fait |
| T-02 | `spike/ocr-cahier` | Comparer les OCR sur 20 à 30 vraies photos | Taux de montants exacts mesuré, D-007 tranchée | Banc prêt, photos attendues |
| T-03 | `feat/cahier-domaine` | Montants, lignes, règles de cohérence, sans OCR ni web | Règles M-01 à M-13 testées | Fait |
| T-04 | `feat/cahier-lecture` | Photo vers lignes proposées, avec confiance | Seuils fixés en T-02 atteints | Code terminé, mesure en attente de vraies photos (D-059) |
| T-05 | `feat/cahier-api` | Envoi, relecture, correction, validation, export, avec `Idempotency-Key` et suivi du parcours (D-037) | Parcours complet vert en hurl et curl | Fait |
| T-06 | `feat/cahier-antifraude` | Doublons, injections, fichiers piégés, limites de débit | Chaque scénario F-xx a son test | Fait |
| T-07 | `refactor/routes-visage` | Regrouper les trois blocs d'erreurs identiques de `face.py` (339 lignes, plafond 300), activer `BLE001` | Moins de 300 lignes, contrat HTTP inchangé | Fait |
| T-08 | `fix/secrets-obligatoires` | Refuser de démarrer hors développement sans secrets (E-004) | Démarrage refusé, prouvé par un test | Fait |
| T-09 | `fix/analyse-non-bloquante` | Sortir le calcul de la boucle d'événements (E-005), avant T-05 | `/health` répond en moins d'une seconde pendant une analyse | Fait |
| T-10 | `fix/cout-token` | Refuser les tokens dont les réglages Argon2 ne sont pas les nôtres (E-009) | Un token piégé est refusé sans calcul, prouvé par un test | Fait |
| T-11 | `fix/envois-pieges` | Partie de T-06 qui n'attend pas les photos : dépendances web, images et envois piégés, limites de débit (F-06, F-08) | Chaque attaque est refusée avant de coûter, prouvé par un test | Fait |
| T-12 | `feat/identite-demandes` | `X-Request-ID`, `X-Device-ID` signé, limites par appareil, journaux sans âge ni genre (D-037) | Deux appareils à la même adresse ne se gênent pas, un appareil inventé est refusé | Fait |

## Reconnaissance de visage (priorité, D-042)

| N° | Branche | Contenu | Terminé quand | Statut |
|---|---|---|---|---|
| T-13 | `feat/visage-reconnaissance` | Modèle libre, comparaison par ressemblance, empreinte chiffrée (D-002, D-008) | Deux photos différentes d'une même personne sont reconnues, E-001 et E-006 corrigés | Terminé |

## Modules suivants
| N° | Branche | Contenu | Terminé quand | Statut |
|---|---|---|---|---|
| T-14 | `feat/preuve-de-vie` | Module 3 : ordres de mouvement au hasard, photos vérifiées, mesure sur de vraies attaques (D-050) | Barres de D-051 tenues, et ce qui n'est pas arrêté est écrit | Code terminé, mesure en attente de volontaires (D-054) |
| T-15 | `feat/page-cahier` | Page du cahier pour téléphone, servie par l'API (D-061) | Parcours complet dans un navigateur, coupure sans doublon | Fait |
| T-16 | `feat/acces-visage` | Clé d'accès pour les routes du visage, obligatoire en production (D-062) | Aucune route `/face` ne répond sans clé, prouvé par un test | Fait |
| T-17 | `feat/identite` | Contrôle d'identité : pièce, portrait et personne présente (D-065) | Chaque verdict a son test, un doute va à un humain | Code terminé, mesure sur de vraies pièces à faire |
| T-18 | `feat/installation` | Installation selon la machine, lecture précise en arrière-plan (D-066) | Le choix se change en une commande, sans toucher au code | Fait |
| T-19 | `feat/identite-pdf` | PDF, HEIC, AVIF, TIFF et BMP pour une pièce d'identité (D-067) | Une vraie carte scannée est lue, un fichier piégé ne touche pas l'API | Fait |
| T-20 | `feat/essai-carte` | Essayer sa carte d'identité avec sa caméra, portrait couché mieux lu (D-068) | Une personne compare seule sa carte et son visage, sans rien montrer | Page prête, à essayer par de vraies personnes |
| T-21 | `feat/essai-telephone` | Faire l'essai avec la caméra d'un téléphone (D-069) | Le téléphone ouvre la page en lisant un code QR, et lui seul | Page prête, à essayer sur un vrai téléphone |
| T-22 | `feat/essai-guide` | Page d'essai guidée en direct, à la voix (D-070) | Une personne réussit du premier coup, sans aide | Visage réussi en vrai, carte à essayer |
| T-23 | `feat/guide-api` | Guidage en direct dans l'API (D-071) | Une autre application peut guider sans code de l'outil d'essai | Fait |
| T-24 | `feat/carte-sur-pc` | Essai avec le téléphone d'un autre, carte restée sur le PC | Le téléphone ne reçoit que le verdict, prouvé par un test | Fait |
| T-25 | `feat/camera-arriere` | Caméra arrière au choix, guidée à la voix (D-072) | Un téléphone à la caméra avant médiocre suffit | Page prête, à essayer sur un vrai téléphone |
| T-26 | `fix/meme-personne` | Moins de refus à tort pendant les mouvements (E-023, D-073) | Refus à tort en baisse, aucun complice accepté | Fait, à confirmer en vrai |
| T-27 | `fix/nettete-lumiere` | Ne plus confondre lumière de côté et flou (E-024, D-074) | Photos nettes de côté acceptées, flou fort refusé | Fait, à confirmer en vrai |
| T-28 | `fix/essai-borne` | Essai limité dans le temps, résultat noté sur le PC, moins de refus à tort (E-025, E-026, D-075, D-076) | La page s'arrête seule, la bonne personne passe plus souvent, une image avance moins | Fait, à confirmer en vrai |

## Définition de « terminé »
1. Test écrit **avant** le code, et vu en échec.
2. Tests unitaires, intégration, bout en bout (hurl, curl) et non-régression verts.
3. Cas d'attaque et de fraude du module testés.
4. `mypy --strict` et `ruff` sans erreur.
5. `DECISIONS.md`, `TASKS.md`, `ERRORS.md` et README des dossiers à jour.

## Journal
- **26/12/2026** : audit de l'existant, défaut du match prouvé, `dev` et `staging` créées en local, documents de suivi écrits.
- **26/12/2026** : plan de T-01 écrit dans `aidd_docs/`, en attente de validation. Essai sur une copie : 15 tests sur 15 passent une fois l'import réparé, 21 erreurs mypy strict à corriger.
- **26/12/2026** : T-01 phase 1 terminée. 24 tests verts et 1 échec attendu (E-001), dont les 15 tests d'origine.
- **26/12/2026** : T-01 phase 2 terminée. mypy strict : 21 erreurs ramenées à 0. ruff : 0 erreur. 49 tests verts et 1 échec attendu (E-001). Couverture : 85 % (cible 80 %). Réponses de l'API identiques sur 36 cas comparés.
- **26/12/2026** : T-01 terminée. 49 tests verts, 1 échec attendu (E-001), 14 requêtes hurl vertes, couverture 85 %. Documentation alignée sur le code. Trouvés en chemin : E-005 (API gelée pendant une analyse) et E-006 (sel lisible dans le token).
- **26/12/2026** : plan de T-03 écrit, en attente de validation. Règles M-09 à M-12 proposées.
- **26/12/2026** : T-03 phase 1 terminée (montants et quantités). 35 nouveaux tests, couverture du domaine 100 %, anciens tests verts. CrossHair : aucun contre-exemple en 5 s par contrat, mais verdict « non confirmé », donc pas une preuve. Le bug volontaire est bien trouvé.
- **26/12/2026** : T-03 phase 2 terminée (lignes, cohérence, suggestions). 100 tests pour le cahier, 49 anciens verts, 1 échec attendu (E-001). Couverture du domaine 100 %. 11 bugs volontaires sur 11 attrapés, 4 000 exemples par propriété sans contre-exemple. Défaut E-007 trouvé et corrigé avant livraison. À confirmer : M-13 et D-019.
- **26/12/2026** : T-03 terminée (page, validation, journal). 148 tests pour le cahier, 49 anciens verts, 1 échec attendu (E-001). Couverture du domaine 100 %, 13 nouveaux bugs volontaires sur 13 attrapés. E-008 trouvé et corrigé. À confirmer sur de vrais cahiers : M-12, D-019, D-024.
- **26/12/2026** : T-08 terminée. Démarrage refusé sans secrets sûrs, vérifié sur l'API réelle. 19 nouveaux tests, 216 verts au total, 1 échec attendu (E-001), 14 requêtes hurl vertes.
- **26/12/2026** : T-09 terminée. `/health` répond en 0,8 s au pire pendant 6 analyses simultanées. 6 nouveaux tests, 222 verts au total, 1 échec attendu (E-001), 14 requêtes hurl vertes, réponses de l'API inchangées sur 36 cas.
- **26/12/2026** : T-02, banc d'essai prêt. 4 moteurs libres, vérifiés sur 6 pages artificielles, qui ne servent pas à choisir. Une correction des chiffres (`s00` relu 500) fait gagner 8 à 10 points sur ces pages. Reste à faire : les vraies photos, 5 pour un premier essai, 20 à 30 pour trancher D-007. Seuils D-029 à valider. 38 nouveaux tests, 260 verts au total, 1 échec attendu (E-001), 14 requêtes hurl vertes.
- **26/12/2026** : seuils D-029 validés (95 % et 80 %). T-02 attend les vraies photos.
- **26/12/2026** : plan de T-07 écrit, en attente de validation. Faille E-009 trouvée en le préparant, d'où T-10.
- **26/12/2026** : T-10 terminée. Tokens piégés refusés sans calcul. 9 nouveaux tests vus en échec avant, 269 verts au total, 1 échec attendu (E-001), 15 requêtes hurl vertes, réponses de l'API inchangées sur 36 cas.
- **26/12/2026** : T-07 terminée. `face.py` passe de 338 à 262 lignes, BLE001 actif. 15 nouveaux tests, 284 verts au total, 1 échec attendu (E-001), 15 requêtes hurl vertes. 22 erreurs volontaires sur 22 attrapées sur le code d'avant, réponses et OpenAPI identiques sur 36 cas.
- **26/12/2026** : plan de T-11 écrit, en attente de validation. T-06 garde F-01, F-02, F-03, F-05 et F-07, après T-05. Trouvés en le préparant : E-010, E-011 et E-012. Rappel : rien n'est en ligne, aucun token existant à ménager.
- **26/12/2026** : T-11 phase 1 terminée. 18 failles connues écartées, essai fait d'abord dans un environnement séparé. 284 tests verts, 1 échec attendu (E-001), 15 requêtes hurl vertes. Trouvé en chemin : E-013. Ajouté à la phase 2 sur demande : nettoyage et compression des images.
- **26/12/2026** : T-11 phase 2 terminée. Images géantes, passes répétées, faux formats et envois énormes refusés avant de coûter ; copie propre et réduction prêtes pour T-05. 41 nouveaux tests, 325 verts au total, 1 échec attendu (E-001), 18 requêtes hurl vertes, 17 erreurs volontaires sur 17 attrapées. Sur 36 réponses comparées, seul changement voulu : une vraie image au mauvais type annoncé est acceptée. Trouvé et corrigé en chemin : E-014.
- **26/12/2026** : T-11 terminée. Débit limité à 30 demandes par minute et par adresse, file limitée à 20 en attente. 18 nouveaux tests, 343 verts au total, 1 échec attendu (E-001), 50 requêtes hurl vertes, 12 erreurs volontaires sur 12 attrapées, 36 réponses inchangées. Charge réelle de 45 envois simultanés : 21 traités, 9 refusés en 503, 15 en 429, `/health` en 0,8 s au pire. E-015 trouvé et corrigé en chemin. Reste ouvert : E-013 (Docker).
- **26/12/2026** : E-013 corrigé, image Docker en Python 3.12, 50 requêtes hurl vertes dessus. T-12 proposée : reconnaître l'appareil et la demande au lieu de la seule adresse.
- **26/12/2026** : D-037 acceptée. Plan de T-12 écrit, en attente de validation. Deux limites ajoutées à D-037 : 15 places par adresse dans la file et 20 appareils créés par heure et par adresse.
- **26/12/2026** : plan de T-12 et limites validés. Phase 1 terminée : `X-Request-ID` sur toutes les réponses, même en panne, et une ligne JSON par demande sans donnée personnelle. 11 nouveaux tests, 354 verts au total, 1 échec attendu (E-001), 50 requêtes hurl vertes, 13 erreurs volontaires sur 13 attrapées, 36 réponses inchangées. E-016 trouvé et corrigé.
- **26/12/2026** : T-12 phase 2 terminée. `POST /appareils` donne un numéro signé, `X-Device-ID` est vérifié avant de lire le contenu, et les journaux relient les appels d'un même appareil sans écrire son numéro. 23 nouveaux tests, 377 verts au total, 1 échec attendu (E-001), 54 requêtes hurl vertes, 13 erreurs volontaires sur 13 attrapées, 36 réponses inchangées.
- **26/12/2026** : T-12 terminée. Limites par appareil, avec un filet par adresse (D-039). 14 nouveaux tests, 391 verts au total, 1 échec attendu (E-001), 56 requêtes hurl vertes, aussi sur l'image Docker reconstruite. 14 erreurs volontaires sur 14 attrapées, 36 réponses inchangées. E-017 : un de mes tests a fait planter VS Code, corrigé et plafonné.
- **26/12/2026** : plan de T-05 écrit, en attente de validation. Il commence par la saisie manuelle, donc sans attendre les photos. L'envoi de la photo viendra avec T-04. D-040 et D-041 proposées.
- **26/12/2026** : plan de T-05 validé avec un code de secours, puis module cahier mis en pause. La reconnaissance de visage devient la priorité (D-042).
- **26/12/2026** : plan de T-13 écrit, en attente de validation. Essai sur 4 visages : SFace et AuraFace reconnaissent une photo recompressée, éclaircie, recadrée ou penchée (0,89 à 0,98), et donnent 0,29 au plus entre personnes différentes. D-043 à D-045 ajoutées.
- **27/12/2026** : T-13 phase 1 terminée. SFace retenu avec un seuil de 0,40 (D-046) : 1,7 % de refus à tort et 1 inconnu accepté sur 4 300 environ, sur des photos publiques. Visages africains pas encore mesurés.
- **27/12/2026** : T-13 phase 2 terminée. YuNet et SFace remplacent InsightFace. Âge, genre et `/face/extract` retirés : **rupture de l'API**. Photos à plusieurs visages, trop petites ou floues refusées (D-047, E-018). 424 tests passés et 1 échec attendu (E-001), 58 requêtes hurl, aussi dans Docker sans internet. 26 erreurs volontaires sur 26 repérées. Image de 712 Mo au lieu de 1,78 Go, 200 Mo de mémoire.
- **27/12/2026** : T-13 terminée. L'API reconnaît une personne sur deux photos différentes : 109 sur 112 par l'API, 0 inconnu accepté sur 112. Empreintes chiffrées, changement de clé possible (D-049). E-001 et E-006 corrigés. 449 tests passés, plus aucun échec attendu, 60 requêtes hurl, aussi dans Docker sans internet. 23 erreurs volontaires sur 23 repérées. Reste à faire : mesure avec des volontaires, avis d'un juriste.
- **27/12/2026** : plan de T-14 écrit, en attente de validation. Essai sur des photos publiques : une photo plate inclinée ne passe presque jamais pour une tête tournée, et une tête tournée reste reconnue (3 refus sur 160 paires). D-050 et D-051 ajoutées.
- **27/12/2026** : tous les plans, présents et à venir, sont validés d'avance par Jorgo. Ordre : T-14, puis le cahier (T-05, T-06, T-04), puis le reste.
- **27/12/2026** : T-14 phase 1 terminée. Défi signé à usage unique et lecture du sens de la tête (D-052). 44 nouveaux tests, 21 erreurs volontaires : 20 repérées, la dernière ne change rien au résultat. Photo plate lue comme tournée : 0,81 %, sous la barre de 1 %.
- **27/12/2026** : T-14 phase 2 terminée. `/face/defis`, `/face/enregistrer` et `/face/verifier` (D-053). 22 nouveaux tests, 18 erreurs volontaires sur 18 repérées.
- **27/12/2026** : T-14 phase 3, code terminé. Page de capture essayée dans un navigateur avec une fausse caméra, protocole et calcul des taux prêts. **Il manque la mesure** : 60 essais de vraies personnes, 60 photos imprimées, 60 photos sur écran. Mode d'emploi dans `bancs/vivant/README.md`.
- **27/12/2026** : reprise du cahier. T-05 phase 1 terminée : base SQLite et journal en ajout seul (D-055). 51 nouveaux tests, 27 erreurs volontaires : 26 repérées, la dernière ne change rien au résultat.
- **27/12/2026** : T-05 phase 2 terminée. Un cahier s'ouvre avec sa clé, se récupère avec un code sur papier, et une demande renvoyée ne compte qu'une fois (D-056). 26 nouveaux tests, 15 erreurs volontaires.
- **27/12/2026** : T-05 phase 3 terminée. Saisir une page, la corriger, la valider, lire les dettes, exporter (D-057). 26 erreurs volontaires : 22 repérées, puis 26 après ajout de 4 contrôles. Suite complète : 661 tests et 84 requêtes hurl verts. Trouvé et corrigé en chemin : E-019.
- **27/12/2026** : T-05 terminée. Phase 4 : suivi du parcours avec accord, effacé après 90 jours (D-058). 22 nouveaux tests, 20 erreurs volontaires sur 20 repérées. Suite complète : 683 tests et 90 requêtes hurl verts. L'envoi d'une photo viendra avec T-04.
- **27/12/2026** : plan de T-04 et de la fin de T-06 dans `aidd_docs/tasks/2026_12/2026_12_27_cahier-lecture/`.
- **27/12/2026** : T-04, code terminé. Une photo devient une page à confirmer (D-059). **Il manque la mesure** sur 20 à 30 vraies photos (T-02), qui peut faire changer de moteur.
- **27/12/2026** : T-06 terminée. Même fichier refusé, même page signalée (D-060). Chaque scénario F-01 à F-08 a son test. 67 erreurs volontaires pour T-04 et T-06 : 63 repérées, puis toutes après ajout de 4 contrôles. 794 tests et 96 requêtes hurl verts, aussi dans Docker.
- **27/12/2026** : T-15 terminée. Page du cahier sous `/application/`, et un cahier se retrouve avec son seul code de secours (D-061). Parcours complet dans Chromium, coupure de réseau comprise. 22 nouveaux tests, 10 erreurs volontaires sur 10 repérées. Suite complète : 816 tests et 103 requêtes hurl verts. **Pas encore essayée** par de vrais commerçants.
- **27/12/2026** : T-16 terminée. Les routes du visage demandent une clé, obligatoire en production (D-062). **À faire dans chaque `.env` de production** : ajouter `VISAGE_ACCES`. 68 nouveaux tests, 8 erreurs volontaires sur 8 repérées. Suite complète : 884 tests et 103 requêtes hurl verts ; refus et accès vérifiés aussi sur l'image Docker.
- **01/01/2027** : E-020 corrigé, une page sans ventes est refusée (D-063). 5 nouveaux tests, 889 tests et 103 requêtes hurl verts. Premières vraies écritures : 6 pages d'école et de notes, sans ventes.
- **01/01/2027** : cinq modèles libres de page entière essayés sur deux vraies pages. Le meilleur fait 6 % de lettres fausses au lieu de 42 %, mais demande 2,4 Go et plus de deux minutes : aucun n'est branché (D-064).
- **01/01/2027** : T-17, code terminé. `/identite/verifier` compare une pièce à la personne présente (D-065). 59 nouveaux tests ou cas, 14 erreurs volontaires : 10 repérées, puis toutes après ajout de contrôles. Suite complète : 948 tests et 109 requêtes hurl verts ; refus et accès vérifiés aussi dans Docker. **Il manque la mesure** sur de vraies pièces, avec l'accord des personnes.
- **01/01/2027** : E-021 corrigé, numéros longs lus et noms coupés signalés.
- **01/01/2027** : T-18 terminée. `python -m services.installer` choisit `leger` ou `precis` selon la machine (D-066). Lecture précise essayée en vrai dans Docker, 2 processeurs et 4 Go : 143 secondes, aucune faute sur une page de ventes simulée. 12 erreurs volontaires : 11 repérées, puis toutes après ajout d'un contrôle.
- **01/01/2027** : T-19 terminée. Une pièce d'identité se lit aussi en PDF, HEIC, AVIF, TIFF et BMP (D-067). Une vraie carte béninoise essayée en local : lignes codées justes et portrait trouvé dans les 8 formats. Elle a révélé qu'un portrait couché n'était pas trouvé : corrigé. 8 erreurs volontaires : 5 repérées, 2 de plus après ajout de contrôles ; la dernière est arrêtée par un second contrôle.
- **01/01/2027** : T-20, page prête. `client/preuve-de-vie` compare une carte à la personne devant la caméra, sans rien afficher de la carte. Essayée dans Chromium avec une fausse caméra. **Il manque l'essai par de vraies personnes.** Un portrait couché faisait refuser la bonne personne 14 fois sur 100 : corrigé (D-068).
- **01/01/2027** : T-21, outil prêt. `capturer --telephone` ouvre la page à un téléphone du même Wi-Fi, avec un code QR. Essayé à l'adresse du Wi-Fi dans Chromium au format téléphone. **Il manque l'essai sur un vrai téléphone.** E-022 trouvé et corrigé en chemin : sans cela, l'essai échouait avec toute vraie caméra. 31 nouveaux tests, 11 erreurs volontaires sur 11 repérées.
- **01/01/2027** : premier essai en vrai, sur deux téléphones. Visage reconnu (« C'est bien vous »), mais **3 essais réussis sur 15** : 8 refus pour la position de la tête, 4 pour une photo floue. Page jugée confuse : T-22.
- **01/01/2027** : T-22, page refaite. Elle juge l'image en direct et ne prend la photo que si elle est bonne. Dans Chromium, avec une tête filmée qui tourne : tous les essais réussis sans aucun refus. **À réessayer sur les vrais téléphones**, surtout celui qui donnait des photos floues.
- **01/01/2027** : T-22 réessayée par Jorgo sur son téléphone, celui qui échouait avant : 2 essais réussis sur 2, sans aucun refus. 22 images sur 72 étaient floues, la page a attendu les nettes : limite de netteté gardée. Reste à essayer avec une vraie carte.
- **01/01/2027** : correction de la ligne précédente, 3 essais réussis sur 3 et non 2 sur 2.
- **01/01/2027** : T-23 terminée. `POST /face/guide` juge une image en direct, avec ses propres limites. La page d'essai l'utilise.
- **01/01/2027** : T-24 terminée. `capturer --telephone --carte <fichier>` : la caméra du PC et celle de Jorgo marchent mal, et sa carte ne doit pas aller sur le téléphone d'un autre.
- **01/01/2027** : essais avec un téléphone emprunté, « Mon visage seulement » : un enregistrement refusé (`DIFFERENT_PEOPLE`), un accepté après 102 images, dont 55 floues. Qui était devant la caméra n'est pas noté : **à refaire**, avec une autre personne et une photo sur un écran. Jorgo ne veut pas utiliser sa carte pour ces essais.
- **01/01/2027** : T-25, page prête. Parcours complet dans Chromium avec la caméra arrière. **Il manque l'essai sur un vrai téléphone.**
- **01/01/2027** : essai de Jorgo avec la page T-25 : 3 images floues sur 56, contre 66 sur 107 juste avant, mais enregistrement refusé (`DIFFERENT_PEOPLE`).
- **01/01/2027** : T-26 terminée. Gauche et droite ne sont plus comparées entre elles, et la page garde la plus nette de trois images. **À confirmer sur un vrai téléphone.**
- **01/01/2027** : essai de Jorgo avec sa caméra arrière : enregistrement accepté, ressemblance la plus faible 0,64 pour 0,40 demandé. 86 images sur 120 dites floues à tort : E-024, corrigé par T-27.
- **01/01/2027** : 5 essais de Jorgo sur son téléphone. Enregistré puis reconnu : bien. Une autre personne refusée : bien. Lui-même refusé ensuite (`DIFFERENT_PEOPLE`, 0,33) : mauvais, E-025. Une image n'a pas été acceptée, mais a passé 3 mouvements sur 4 : mauvais, E-026.
- **01/01/2027** : T-28, code terminé. Défauts reproduits avant, tests verts après, parcours complet dans Chromium. **À confirmer en vrai** : lui-même, une autre personne, une image.
- **01/01/2027** : T-28, suite complète : 1077 tests et 113 requêtes hurl verts.
