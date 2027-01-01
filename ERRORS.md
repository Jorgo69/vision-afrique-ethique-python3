<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 11:45
 * @ Description: Journal des erreurs : cause, correction, leçon
 */
-->

# Journal des erreurs

Même règle que `DECISIONS.md` : on ajoute, on n'efface pas.

## E-001 : `/face/match` reconnaît un fichier, pas une personne
- **Constat (26/12/2026)** : même photo recompressée, éclaircie ou recadrée de 10 px : refusée.
- **Cause** : comparaison par hash exact (D-001).
- **Pourquoi non détecté** : le test comparait une photo à elle-même.
- **Leçon** : tester avec deux photos différentes d'une même personne.
- **Suivi (26/12/2026)** : documenté par `test_match_meme_photo_recompressee`, en échec attendu.
- **Correction (27/12/2026)** : comparaison par ressemblance (T-13, D-049). Essai par l'API sur des photos publiques : 109 personnes sur 112 reconnues sur une autre photo, 0 inconnu accepté sur 112.
- **Statut** : corrigé

## E-002 : la suite de tests ne démarre pas
- **Constat (26/12/2026)** : `ImportError` sur `load_insightface_model` dans `tests/conftest.py`.
- **Cause** : fonction supprimée lors du passage au chargement différé, tests non relancés.
- **Leçon** : aucune fusion sans suite verte.
- **Correction (26/12/2026)** : modèle chargé à la demande, seulement pour les tests qui le demandent.
- **Statut** : corrigé (T-01, phase 1)

## E-003 : le README promet ce qui n'existe pas
- **Constat (26/12/2026)** : rate limiting absent du code, fichiers LICENSE et CONTRIBUTING absents, « 15 tests passent » faux.
- **Correction (26/12/2026)** : README, docs/api/API.md et page /docs alignés sur le code. Liens morts retirés.
- **Statut** : corrigé (T-01, phase 3)

## E-004 : secrets par défaut utilisés en silence
- **Constat (26/12/2026)** : sans `.env`, l'API démarre avec des secrets écrits dans `core/config.py`, visibles dans le dépôt public.
- **Risque** : des tokens de production protégés par un secret connu de tous.
- **Correction prévue** : refuser de démarrer hors développement si les secrets manquent (T-08).
- **Aggravant (26/12/2026)** : sans `.env`, l'API se croyait en développement. Un contrôle limité à la production n'aurait donc rien vu. Des secrets d'exemple copiés tels quels passaient aussi.
- **Correction (26/12/2026)** : aucun secret par défaut, 32 caractères au moins, deux valeurs différentes, exemples publics interdits en production, et `production` comme environnement par défaut.
- **Statut** : corrigé (T-08)

## E-005 : toute l'API gèle pendant une analyse
- **Constat (26/12/2026)** : `/health` répond en 0,08 s au repos, mais attend jusqu'à 16 s pendant une analyse de visage (PC chargé).
- **Cause** : routes `async` qui lancent un calcul long directement dans la boucle d'événements.
- **Risque** : une seule personne peut bloquer tous les autres utilisateurs. L'OCR du cahier aurait le même défaut.
- **Correction prévue** : exécuter le calcul hors de la boucle, avec un nombre d'analyses simultanées limité (T-09).
- **Correction (26/12/2026)** : analyse et hachage exécutés dans un fil séparé, un seul à la fois par défaut (`ANALYSES_SIMULTANEES`).
- **Mesure après correction** : 6 analyses lancées ensemble, `/health` répond en 0,8 s au pire et les 6 aboutissent.
- **Trouvé en chemin** : plusieurs premières demandes pouvaient charger le modèle plusieurs fois. Un verrou l'empêche.
- **Reste à faire** : la file d'attente n'a pas de limite, donc des envois massifs peuvent remplir la mémoire. Prévu en T-06 (F-08).
- **Fait le 26/12/2026 (T-11 phase 3)** : 20 demandes en attente au plus, 503 au-delà.
- **Statut** : corrigé (T-09)

## E-006 : une partie du second secret est lisible dans chaque token
- **Constat (26/12/2026)** : les 16 premiers caractères de `VISION_SECRET_PART2` servent de sel, et Argon2 écrit le sel en clair (base64) dans le token.
- **Risque** : ce secret n'en est pas un, et le sel est le même pour tout le monde.
- **Atténuation** : `VISION_SECRET_PART1` n'apparaît pas dans le token.
- **Correction (27/12/2026)** : `VISION_SECRET_PART2` et le hachage ont disparu. Un test cherche la clé et l'empreinte dans le token (T-13, D-049).
- **Statut** : corrigé

## E-007 : suggestion tirée d'un total douteux
- **Constat (26/12/2026)** : total 3 000, déjà payé 20 000, 2 sacs, prix illisible : le système proposait un prix de 1 500.
- **Cause** : le total était jugé sûr si aucun calcul ne donnait une autre valeur, sans regarder si le payé le dépassait.
- **Trouvé par** : un test par propriétés, à la deuxième exécution seulement. La première était verte.
- **Correction** : un payé ou un reste supérieur au total rend celui-ci douteux. Cas ajouté aux tests.
- **Leçon** : 100 % de couverture ne prouve pas que la logique est juste (D-021).
- **Statut** : corrigé (T-03, phase 2), jamais livré

## E-008 : une écriture pouvait être remplacée deux fois
- **Constat (26/12/2026)** : un historique falsifié avec deux remplaçantes de la même ligne était accepté, et la vente comptée deux fois.
- **Portée** : impossible par les opérations normales, seulement en reconstruisant un journal à la main ou depuis une base modifiée.
- **Trouvé par** : relecture, alors que tous les tests étaient verts.
- **Correction** : une seule remplaçante par écriture annulée. Cas ajouté aux tests.
- **Statut** : corrigé (T-03, phase 3), jamais livré

## E-009 : un token piégé peut bloquer les analyses
- **Date** : 26/12/2026
- **Statut** : Corrigé le 26/12/2026 (T-10)
- **Constat** : `/face/match` reçoit le token de l'appelant, et Argon2 lit dedans combien de temps et de mémoire dépenser.
- **Mesure sur `verify_token`** : 0,1 s avec un token normal, 4,2 s avec `t=80`, et 562 Mo de mémoire avec `m=512 Mo`. Rien ne limite ces valeurs côté API.
- **Conséquence** : les calculs passent un par un (D-027), donc une seule demande peut bloquer toutes les analyses, ou épuiser la mémoire.
- **Correction** : `verify_token` n'accepte que la forme exacte de nos tokens et répond `False` sinon, sans rien calculer.
- **À savoir** : changer les réglages Argon2 rendra les anciens tokens invalides. Voir D-031.

## E-010 : dépendances web avec des failles publiques
- **Date** : 26/12/2026
- **Statut** : Corrigé le 26/12/2026 (T-11 phase 1)
- **Constat** : la base OSV liste 9 failles pour `python-multipart` 0.0.6, 7 pour `starlette` 0.27.0, 1 pour `python-dotenv` et 1 pour `pytest`. Plusieurs permettent de bloquer l'API avec un formulaire piégé.
- **À savoir** : toutes ne nous touchent pas (certaines visent Windows ou des fonctions non utilisées). `pillow` 12.0.0, installé sans être déclaré, en a aussi beaucoup, mais l'API ne s'en sert pas aujourd'hui.
- **Correction** : versions corrigées figées dans `requirements.txt`. Dans le `venv`, 8 paquets indirects qui avaient des failles sont aussi à jour (`h11`, `urllib3`, `certifi`, `onnx`…).
- **Reste** : une faille de `pillow` 13.0.0 sans correctif publié (GHSA-rr9w-vmjp-9cg9), dans `ImageMath`, que l'API n'utilise pas.

## E-011 : un petit fichier peut prendre presque 1 Go
- **Date** : 26/12/2026
- **Statut** : Corrigé le 26/12/2026 (T-11 phase 2)
- **Mesure** : un PNG de 0,14 Mo (12 000 × 12 000) prend 880 Mo et 4,9 s une fois ouvert. La limite de 10 Mo ne regarde que le fichier compressé.
- **Correction** : dimensions lues dans l'en-tête, refus au-delà de 50 mégapixels sans ouvrir l'image. Le même fichier est refusé en 0,04 s.

## E-012 : un envoi énorme est reçu en entier avant d'être refusé
- **Date** : 26/12/2026
- **Statut** : Corrigé le 26/12/2026 (T-11 phase 2)
- **Mesure** : 200 Mo envoyés sont tous reçus, puis chargés en mémoire (pic de 411 Mo), avant la réponse `IMAGE_TOO_LARGE`.
- **Correction** : refus immédiat si la taille annoncée dépasse 11 Mo, sinon réception coupée vers 11 Mo. Pic de mémoire de l'API pendant ces attaques : 225 Mo, contre 212 Mo au repos.

## E-013 : l'image Docker utilise un Python trop ancien
- **Date** : 26/12/2026
- **Statut** : Corrigé le 26/12/2026
- **Constat** : le `Dockerfile` part de Python 3.11, mais `services/execution.py` utilise une écriture de Python 3.12 depuis T-09. L'API ne démarrerait pas dans Docker.
- **Preuve** : ce fichier, analysé avec les règles de Python 3.11, donne une erreur de syntaxe. L'image n'a pas été construite.
- **Correction prévue** : passer à `python:3.12-slim`, construire l'image et y jouer hurl.
- **Correction** : `python:3.12-slim`. Panne reproduite avec l'ancienne image, puis 50 requêtes hurl vertes sur la nouvelle. Tests, documents et photos ne sont plus copiés dans l'image.

## E-014 : un petit JPEG peut occuper l'analyse pendant des heures
- **Date** : 26/12/2026
- **Statut** : Corrigé le 26/12/2026 (T-11 phase 2)
- **Constat** : un JPEG progressif peut répéter la même passe, et chaque passe fait reparcourir toute l'image. La limite de dimensions n'y change rien.
- **Mesure** : 0,33 Mo et 500 passes, pour 49 mégapixels, prennent 31 s. Un fichier de 10 Mo pourrait contenir plus de 100 000 passes.
- **Correction** : 30 passes au plus (une photo normale en a une dizaine) et 1 000 blocs au plus. Le même fichier est refusé en 0,03 s.
- **Aussi corrigé** : un fichier rempli de blocs vides occupait Pillow près de 4 s. Il est refusé en 0,24 s.
- **Trouvé par** : mesure faite avant d'écrire la correction de E-011.

## E-015 : l'adresse de l'appelant pouvait être inventée
- **Date** : 26/12/2026
- **Statut** : Corrigé le 26/12/2026 (T-11 phase 3), jamais livré
- **Constat** : lancé sans option, uvicorn remplace l'adresse d'un appelant local par celle écrite dans `X-Forwarded-For`. La limite de débit se contournait en changeant cet en-tête, sans que notre code le lise.
- **Correction** : `--no-proxy-headers` au lancement (Dockerfile, README, tests). Un test vérifie sa présence dans le Dockerfile.

## E-016 : l'âge et le genre estimés étaient écrits dans les journaux
- **Date** : 26/12/2026
- **Statut** : Corrigé le 26/12/2026 (T-12 phase 1)
- **Constat** : chaque analyse écrivait `âge=…, genre=…`. Reliées à un numéro de demande ou d'appareil, ces données décriraient une personne.
- **Correction** : l'analyse écrit seulement « Visage analysé ». Un test cherche âge, genre, token, empreinte et adresse réseau dans les journaux après un parcours complet.
- **Aussi corrigé** : le texte des erreurs n'est plus écrit pour les pannes, seulement leur type et leur emplacement. `security.py` passe par les journaux au lieu de `print`.
- **À savoir** : le journal d'accès d'uvicorn écrit l'adresse réseau. Il est coupé par `--no-access-log` (Dockerfile, README).

## E-017 : un test sans fin a saturé la mémoire du PC et fait planter VS Code
- **Date** : 26/12/2026, 23:24
- **Statut** : Corrigé le 26/12/2026, jamais livré
- **Constat** : un test de T-12 phase 2 fournissait un contenu sans fin. Lancé avant que le contrôle existe, il a pris 4,5 Go. Le système a tué VS Code pour libérer la mémoire.
- **Preuve** : journal du noyau, `Out of memory: Killed process (code)`, avec le processus Python du test en tête de liste.
- **L'API n'est pas touchée** : un million de morceaux d'un octet la laissent à 204 Mo.
- **Correction** : contenu fini dans le test. Les tests lourds se lancent maintenant avec un plafond de mémoire (voir `tests/README.md`).
- **Leçon** : un test doit s'arrêter seul, même quand la protection qu'il vérifie n'existe pas encore.

## E-018 : le premier visage trouvé était pris, même s'il y en avait dix
- **Date** : 26/12/2026 (vu en préparant T-13)
- **Statut** : Corrigé le 27/12/2026 (T-13 phase 2)
- **Constat** : sur une photo de groupe, l'API choisissait un visage sans le dire. Une photo floue était acceptée comme une autre.
- **Correction** : refus `MULTIPLE_FACES`, `FACE_TOO_SMALL` et `FACE_BLURRY`, chacun avec un conseil (D-047).

## E-019 : un caractère impossible dans un texte faisait tomber la demande en 500
- **Date** : 27/12/2026 (vu en testant T-05 phase 3)
- **Statut** : Corrigé le 27/12/2026, jamais livré
- **Constat** : un nom contenant la moitié d'un caractère (`"\ud800"`) était bien refusé, mais la réponse de refus recopiait ce texte et ne pouvait pas s'écrire.
- **Aussi** : ces refus répétaient le contenu envoyé, donc des noms et des montants.
- **Correction** : `api/erreurs_saisie.py` nomme seulement le champ et la raison.

## E-020 : une page d'école devenait une liste de ventes vides
- **Date** : 01/01/2027 (vu sur les premières vraies photos)
- **Statut** : Corrigé le 01/01/2027
- **Constat** : 6 pages d'école et de notes donnaient chacune 15 à 28 « ventes » sans somme, à jeter.
- **Correction** : refus avec un message clair (D-063).

## E-021 : une pièce au numéro de plus de neuf signes était refusée
- **Date** : 01/01/2027 (question de Jorgo sur les « < »)
- **Statut** : Corrigé le 01/01/2027
- **Constat** : la norme met alors la fin du numéro plus loin sur la ligne. Ses deux exemples officiels donnaient `lignes_codees_illisibles`.
- **Correction** : numéro lu en entier, avec son chiffre de contrôle. Un nom peut-être coupé est aussi signalé (`nom_coupe`).
- **À surveiller** : sur une image de presse de la carte béninoise, les deux lignes visibles font 31 signes au lieu de 30, et le dernier chiffre est faux. Numéro et dates sont justes. Rien n'est assoupli avant d'avoir vu de vraies cartes.
- **Suite du 01/01/2027** : une vraie carte béninoise respecte la norme, trois lignes de 30 signes et tous les contrôles justes. L'image de presse n'était pas fidèle : le contrôle reste strict.

## E-022 : servie sous une autre adresse, l'API refusait les vraies photos
- **Date** : 01/01/2027 (vu en essayant la page avec une photo lourde)
- **Statut** : Corrigé le 01/01/2027
- **Constat** : la page de capture sert l'API sous `/api`. L'API ne reconnaissait plus ses adresses et appliquait aux photos la limite des textes, 256 Ko.
- **Aussi** : la limite de création d'appareils ne s'appliquait plus, et un numéro d'appareil faux ne pouvait plus être remplacé.
- **Pourquoi pas vu avant** : les photos de la fausse caméra étaient trop légères.
- **Correction** : `services/adresse.py` retire le début ajouté, et toutes les limites l'utilisent.
- **Leçon** : essayer avec des photos du poids d'une vraie caméra.

## E-023 : la bonne personne refusée parce que sa gauche ne ressemblait pas assez à sa droite
- **Date** : 01/01/2027 (deux refus `DIFFERENT_PEOPLE` vus pendant les essais en vrai)
- **Statut** : Corrigé le 01/01/2027. **Cause des deux refus réels non prouvée** : leur ressemblance n'avait pas été notée, et qui était devant la caméra n'est pas confirmé.
- **Constat** : les 4 photos étaient comparées deux à deux, donc aussi la tête à gauche contre la tête à droite.
- **Correction** : chaque photo tournée est comparée à chaque photo de face, et aux photos du même sens (D-073).

## E-024 : une photo nette dite floue quand la lumière vient de côté
- **Date** : 01/01/2027 (trouvé grâce à un essai de Jorgo sur son téléphone)
- **Statut** : Corrigé le 01/01/2027, à confirmer en vrai
- **Constat** : de face, sa caméra donnait 21 à 27 pour une limite à 5. Tête tournée : 4, sans bouger, pendant 18 secondes, puis de nouveau 21 une fois de face. Ce n'était donc pas du flou.
- **Cause probable** : la finesse était divisée par le contraste de tout le visage. Une moitié claire et une moitié dans l'ombre font grimper ce contraste. Reproduit sur des photos publiques avec une lumière de côté simulée : 30 à 35 % de photos nettes refusées.
- **Correction** : finesse comparée au contraste du voisinage, zone par zone (D-074).
- **Leçon** : j'ai d'abord accusé le téléphone. Regarder la mesure dans le temps, pas seulement son total.

## E-025 : la bonne personne encore refusée quand elle tourne la tête
- **Date** : 01/01/2027 (essai de Jorgo, seul devant la caméra)
- **Statut** : Réduit le 01/01/2027, pas supprimé
- **Constat** : ses quatre photos étaient nettes, mais la ressemblance la plus faible était de 0,33 pour 0,40 demandé. Ses autres essais donnaient 0,46, 0,56 et 0,64.
- **Cause** : une tête tournée ressemble moins à la même tête de face. Il suffit d'une photo trop faible sur quatre pour tout refuser.
- **Correction** : 0,35 entre une photo tournée et une photo de face (D-075).
- **Reste** : un essai à 0,33 serait encore refusé. Descendre plus bas laisserait passer trop de complices.

## E-026 : une image a passé trois mouvements sur quatre, et la page continuait sans fin
- **Date** : 01/01/2027 (essai de Jorgo avec une image)
- **Statut** : Page corrigée le 01/01/2027. **Protection contre une image à confirmer en vrai**
- **Constat** : l'image n'a pas été acceptée, mais elle a passé la face, un côté après 106 images jugées, puis un autre mouvement. La page cherchait encore après 178 secondes, pour un défi de 90.
- **Cause** : la page cherchait sans limite et prenait la première image qui semblait tournée. En inclinant l'image assez longtemps, on finit par en trouver une.
- **Correction** : 20 secondes par côté, mouvement confirmé par une deuxième image, arrêt avant la fin du défi (D-076).
- **Leçon** : un guide qui aide la personne aide aussi le tricheur. Il faut limiter les essais, pas seulement les juger.
