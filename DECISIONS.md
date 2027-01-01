<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 11:45
 * @ Description: Registre des décisions : on ajoute, on n'efface jamais
 */
-->

# Registre des décisions

## Règle du registre
- Une décision écrite n'est **jamais effacée ni réécrite**.
- Pour la remplacer : ajouter une nouvelle entrée en bas, qui cite l'ancienne et dit pourquoi elle change.
- Seule modification permise sur une ancienne entrée : sa ligne **Statut** (`Remplacée par D-XXX`).
- Avant de proposer une idée, chercher ici si elle a déjà été écartée, et pourquoi.
- Statuts : `Proposée`, `Acceptée`, `Écartée`, `Remplacée par D-XXX`.

---

## D-001 : Token de visage = hash SHA-256 + Argon2
- **Date** : novembre 2025 (notée après coup le 26/12/2026)
- **Statut** : Remplacée par D-002. **Obsolète depuis le 27/12/2026**, remplacée par D-049
- **Pourquoi à l'époque** : ne jamais stocker l'empreinte brute du visage.
- **Pourquoi abandonnée** : un hash exige une entrée identique au bit près, alors que deux photos d'une même personne diffèrent toujours. Mesuré le 26/12/2026 : la même photo recompressée en JPEG q90 est refusée, malgré une similarité cosinus de 0,999.
- **Ne pas y revenir sauf si** : on utilise un schéma conçu pour des données bruitées (fuzzy extractor, chiffrement homomorphe).

## D-002 : Visage = empreinte chiffrée + seuil de similarité
- **Date** : 26/12/2026
- **Statut** : Acceptée, détaillée par D-049 (27/12/2026)
- **Quoi** : chiffrer l'empreinte au repos, puis comparer par similarité cosinus avec un seuil mesuré.
- **Conséquence** : l'empreinte redevient déchiffrable par le serveur. La gestion des clés devient critique, et la promesse « irréversible » du README est à retirer.

## D-003 : Trois modules, en commençant par le cahier
- **Date** : 26/12/2026
- **Statut** : Remplacée par D-042 pour l'ordre des modules
- **Quoi** : garder les trois pistes dans un seul projet : 1) cahier vers données, 2) reconnaissance faciale réparée, 3) preuve de vie.
- **Pourquoi cet ordre** : le cahier ne touche pas à la biométrie et répond à un usage concret. La preuve de vie dépend du module visage.

## D-004 : Branches
- **Date** : 26/12/2026
- **Statut** : Acceptée
- **Quoi** : `main` (production), `staging` (validation), `dev` (intégration). Tout travail se fait sur `feat/*`, `fix/*`, `docs/*`, etc., créées depuis `dev`.
- **Chemin** : branche dédiée, puis `dev`, puis `staging`, puis `main`, tests verts à chaque étape.
- **Départ** : `dev` et `staging` partent de `render/deploy/docker`, la branche la plus avancée. `main` est en retard de 7 commits et ne bougera qu'à la première version validée.

## D-005 : Langage = Python strictement typé
- **Date** : 26/12/2026
- **Statut** : Acceptée (voir D-012)
- **Quoi** : `mypy --strict`, Pydantic en mode strict, types dédiés pour les montants et quantités, `Any` interdit dans le métier.
- **Preuves** : tests de propriétés (Hypothesis) et recherche automatique de contre-exemples (CrossHair) sur le calcul des montants.
- **Limite connue** : cela réduit fortement les erreurs, mais ce n'est pas une preuve mathématique complète.
- **Pourquoi pas Rust maintenant** : les outils OCR sont en Python, et le temps de calcul sera surtout dans l'OCR, déjà en code natif.
- **Rouvrir si** : une mesure montre que notre propre code est le goulot, ou si l'on veut une preuve plus forte du noyau de calcul.

## D-006 : Rattle (langage à vérification formelle)
- **Date** : 26/12/2026
- **Statut** : Écartée pour l'instant
- **Pour** : le compilateur bloque si le code ne respecte pas son contrat. C'est exactement l'esprit recherché.
- **Contre** : aperçu de recherche non maintenu, sans audit de sécurité, déconseillé en production, limité à Linux x86-64 (d'après la presse, dépôt officiel non consulté).
- **Rouvrir si** : une version stable, maintenue et auditée sort.
- **Source** : Help Net Security, article du 21/12/2026

## D-007 : Lecture par petits modèles locaux + règles métier
- **Date** : 26/12/2026
- **Statut** : Proposée, à confirmer par la mesure (tâche T-02)
- **Quoi** : OCR existant exécuté sur CPU, sans service d'IA externe, puis règles de cohérence et lexique propre à chaque commerçant, enrichi par ses corrections.
- **Candidats** : PP-OCRv5 latin (via RapidOCR/ONNX) et Tesseract.
- **Risque principal** : aucune mesure trouvée sur l'écriture manuscrite française. Licence des poids à vérifier à la source.
- **Rouvrir si** : la lecture mesurée est insuffisante. Options : entraîner un petit modèle sur les chiffres, ou proposer un cahier imprimé avec des cases.

## D-008 : Modèle buffalo_l (InsightFace)
- **Date** : 26/12/2026
- **Statut** : Écartée pour tout usage commercial sans licence
- **Pourquoi** : poids réservés à la recherche non commerciale ; seul le code est sous licence MIT.
- **Alternative à évaluer** : YuNet + SFace, annoncés sous Apache-2.0 (à vérifier).
- **Source** : https://www.insightface.ai/solutions/face-recognition-licensing

## D-009 : Développement avec le framework jai-
- **Date** : 26/12/2026
- **Statut** : Acceptée
- **Quoi** : `jai-dev:01-plan`, puis `02-implement`, `03-assert`, `05-review`. Les plans vont dans `aidd_docs/`.
- **Pourquoi** : avancer plus vite et plus sûrement, avec un plan validé avant chaque code.
- **Limite** : les commits et les push restent faits par Jorgo.

## D-010 : Uniquement des composants gratuits sous licence libre
- **Date** : 26/12/2026
- **Statut** : Acceptée
- **Quoi** : bibliothèques, modèles et services gratuits, sous licence permissive (MIT, Apache-2.0, BSD). Vérifier séparément la licence du code et celle des poids des modèles.
- **Conséquence** : l'option « payer une licence » de D-008 est fermée. Le modèle `buffalo_l` devra être remplacé dans le module visage.

## D-011 : Commits, PR, fusions et push
- **Date** : 26/12/2026
- **Statut** : Acceptée, remplace la ligne « Limite » de D-009
- **Quoi** : ils peuvent être faits pendant le développement, uniquement sous le compte Jorgo69.

## D-012 : Validation des choix proposés
- **Date** : 26/12/2026
- **Statut** : Acceptée
- **Quoi** : D-005 (Python strictement typé) et le plan de T-01 sont validés. D-007 reste à confirmer par la mesure (T-02).

## D-013 : Outils de vérification
- **Date** : 26/12/2026
- **Statut** : Acceptée (application de D-005)
- **Quoi** : `mypy --strict`, `ruff` et `pytest-cov`, configurés dans `pyproject.toml`. Gratuits, licence MIT.
- **Seule exception de typage** : `insightface`, qui ne fournit pas de types. Des `Protocol` fixent ce qu'on en attend.
- **Règle ruff non activée** : `BLE001` (capture de toute exception). L'activer demande de revoir la gestion d'erreurs, donc le comportement. À reprendre avec T-07.
- **Copies `* copy.py`** : conservées, mais hors vérifications.

## D-014 : Un seul dépôt, public
- **Date** : 26/12/2026
- **Statut** : Acceptée
- **Écarté** : un second dépôt privé pour travailler, le public ne servant que de vitrine.
- **Pourquoi** : l'idée n'est pas secrète. Le dépôt privé ne devait protéger que les photos de cahiers, et elles n'iront sur aucun dépôt.
- **Photos de test réelles** : dans `donnees-privees/`, dossier local ignoré par git. Seuls les résultats chiffrés sont publiés.
- **Rouvrir si** : il faut partager les photos avec quelqu'un, ou garder une partie du code privée.

## D-015 : Hypothesis (MPL-2.0) et CrossHair (MIT)
- **Date** : 26/12/2026
- **Statut** : Acceptée (voir D-017)
- **Quoi** : les utiliser en développement pour chercher des contre-exemples aux calculs.
- **Point d'attention** : Hypothesis est gratuit et libre, mais sous MPL-2.0, absente de la liste de D-010. Il sert seulement aux tests, n'est pas livré avec l'API et n'impose rien à la licence de notre code.
- **Essai** : CrossHair a trouvé en 1,4 s un bug volontaire qui n'apparaissait que pour la quantité 7.
- **Limite** : ne rien trouver n'est pas une preuve totale.
- **Si refusé** : garder CrossHair et écrire à la main des tests sur des valeurs tirées au hasard.

## D-016 : Quantités en millièmes entiers
- **Date** : 26/12/2026
- **Statut** : Acceptée (voir D-017)
- **Quoi** : 2,5 est stocké 2500.
- **Écarté** : `float` (0,1 + 0,2 ne donne pas exactement 0,3) et `Decimal` (exact, mais arrondit selon un réglage global et se vérifie moins bien automatiquement).
- **Limite** : un tiers exact n'est pas représentable.

## D-017 : Validation du plan T-03
- **Date** : 26/12/2026
- **Statut** : Acceptée
- **Quoi** : plan T-03, règles M-09 à M-12, D-015 et D-016 validés.
- **Licences** : D-010 est précisée. La MPL-2.0 est admise pour les outils de développement ; pour ce qui est livré, on garde MIT, Apache-2.0 et BSD.
- **À confirmer sur le terrain** : M-12, un cahier sans mention de paiement veut-il vraiment dire « payé » ?

## D-018 : Absent et illisible sont deux états distincts
- **Date** : 26/12/2026
- **Statut** : Acceptée (plan T-03, phase 2)
- **Quoi** : un champ est lu, `ABSENT` ou `ILLISIBLE`. Jamais `None`, jamais zéro par défaut.
- **Pourquoi** : « reste » absent veut souvent dire « rien à payer », alors qu'un reste illisible peut cacher une dette.
- **Écarté** : `None` pour les deux cas, car la différence serait perdue dès la lecture.

## D-019 : Une date de plus d'un an est à vérifier
- **Date** : 26/12/2026
- **Statut** : Acceptée (confirmée le 26/12/2026 avec M-13), à mesurer sur de vrais cahiers
- **Pourquoi** : une année mal lue est plus probable qu'une photo de cahier vieux de plus d'un an. La ligne n'est pas refusée, seulement signalée.
- **Rouvrir si** : des commerçants numérisent d'anciens cahiers. La valeur est `AGE_MAXIMAL` dans `coherence.py`.

## D-020 : Se taire plutôt que deviner
- **Date** : 26/12/2026
- **Statut** : Acceptée (application de M-05)
- **Quoi** : une valeur n'est suggérée que si les autres champs n'en permettent qu'une seule. Le domaine n'offre aucune fonction pour l'appliquer.
- **Exception assumée** : si quantité × prix contredit le total et que le paiement ne tranche pas, on suggère le produit. L'erreur la plus courante attendue est le zéro oublié. À mesurer sur de vraies photos.
- **Pourquoi** : une mauvaise suggestion acceptée machinalement fausse les comptes sans laisser de doute.

## D-021 : Tester les tests
- **Date** : 26/12/2026
- **Statut** : Acceptée
- **Quoi** : pour chaque règle métier, introduire des bugs dans une copie et vérifier que la suite les attrape. 500 exemples par propriété au lieu de 100.
- **Pourquoi** : avec 100 % de couverture et tout au vert, un défaut réel (E-007) et deux bugs volontaires passaient encore.
- **Outil** : fait avec un script jetable. À automatiser seulement si cela devient régulier.

## D-022 : Une somme inconnue ne s'accepte pas, elle se corrige
- **Date** : 26/12/2026
- **Statut** : Acceptée (application de M-08 et M-09)
- **Quoi** : le commerçant peut accepter un rabais ou un nom manquant, mais pas un total, un payé ou un reste inconnu ou contradictoire.
- **Pourquoi** : la dette du client serait inventée. Toute vente validée vérifie donc payé + reste = total.

## D-023 : Corriger par annulation et remplacement
- **Date** : 26/12/2026
- **Statut** : Acceptée (application de M-06)
- **Quoi** : l'ancienne écriture reste, une annulation motivée la neutralise, une nouvelle la remplace. L'historique est revérifié à chaque ouverture du journal.
- **Écarté** : modifier la ligne et garder l'ancienne valeur ailleurs, car les deux finissent par diverger.
- **Mesure** : 50 000 écritures revérifiées en 40 ms.
- **Limite** : le journal repère un historique impossible, pas un montant modifié directement en base. À traiter en T-06 (F-03).

## D-024 : Le total de page ne compte que les ventes
- **Date** : 26/12/2026
- **Statut** : Proposée, à confirmer avec de vrais cahiers
- **Pourquoi** : un remboursement n'est pas une vente (M-11).
- **Alternative possible** : certains commerçants notent peut-être l'argent reçu dans la journée, soit payé + remboursements.
- **En attendant** : un total différent est signalé et reste acceptable. Rien n'est bloqué.

## D-025 : Regrouper les clients par nom, sans deviner
- **Date** : 26/12/2026
- **Statut** : Acceptée, à compléter en T-04
- **Quoi** : majuscules et espaces ignorés. Les orthographes proches restent séparées.
- **Limite connue** : deux personnes portant le même nom sont confondues. Il faudra un surnom ou un téléphone.
- **Pourquoi ne pas fusionner** : attribuer la dette de Hawa à Awa est pire que d'afficher deux lignes.

## D-026 : Refuser de démarrer plutôt que démarrer sans protection
- **Date** : 26/12/2026
- **Statut** : Acceptée (T-08)
- **Quoi** : sans secrets sûrs, l'API s'arrête avec un message qui dit quoi faire, sans afficher les valeurs reçues. L'environnement par défaut est `production`.
- **Écarté** : un simple avertissement dans les journaux, car personne ne le lit.
- **Écarté** : générer un secret au démarrage, car les tokens deviendraient invalides à chaque redémarrage.
- **Conséquence** : un déploiement sans ses variables d'environnement ne démarre plus. C'est voulu.

## D-027 : Calculs lourds dans un fil séparé, un à la fois
- **Date** : 26/12/2026
- **Statut** : Acceptée (T-09)
- **Quoi** : `services/execution.py` fournit `hors_boucle`, à utiliser aussi pour l'OCR du cahier.
- **Pourquoi un seul à la fois** : une analyse utilise déjà plusieurs cœurs, et chaque analyse de plus consomme de la mémoire.
- **Écarté pour l'instant** : une file de tâches avec Redis ou Celery. Plus robuste, mais un service de plus à installer et surveiller.
- **Rouvrir si** : les attentes deviennent longues, ou s'il faut plusieurs serveurs.

## D-028 : Les OCR comparés, et comment
- **Date** : 26/12/2026
- **Statut** : Acceptée (T-02). Ne tranche pas D-007
- **Quoi** : PP-OCRv5 latin, PP-OCRv6 petit et moyen (via RapidOCR), et Tesseract français. Tout tourne sur le PC.
- **Licences** : PP-OCR, RapidOCR, Tesseract et son modèle français en Apache-2.0 ; tesserocr et onnxruntime en MIT.
- **Mesure principale** : les montants retrouvés au franc près, et non les caractères. Une lettre fausse dans un nom gêne, un zéro perdu change la dette.
- **Environnement séparé** : `bancs/ocr/venv`, hors de l'API et de Docker, tant que le choix n'est pas fait.
- **Résultats sur 6 pages artificielles (101 montants), pour vérifier l'outil seulement** :

| Moteur | Montants exacts | Après correction | Inventés après correction | Temps par page | Mémoire |
|---|---|---|---|---|---|
| PP-OCRv5 latin | 79,2 % | 87,1 % | 3 | 3,7 s | 524 Mo |
| PP-OCRv6 petit | 83,2 % | 91,1 % | 0 | 4,3 s | 554 Mo |
| Tesseract français | 63,4 % | 73,3 % | 8 | 0,7 s | 120 Mo |
| PP-OCRv6 moyen (1 seule page, facile) | 100 % | 100 % | 0 | 127 s | 747 Mo |

- **Pourquoi ne pas choisir maintenant** : ces pages sont écrites avec des polices, pas à la main. Les vrais cahiers seront sans doute plus durs.
- **PP-OCRv6 moyen** : trop lent sur ce PC, lancé seulement sur demande.
- **À surveiller** : les PP-OCR dépassent 500 Mo à eux seuls, sans compter le modèle de visage. L'hébergement devra suivre.

## D-029 : Seuils pour décider après les vraies photos
- **Date** : 26/12/2026
- **Statut** : Acceptée le 26/12/2026, avant tout résultat sur de vraies photos
- **Quoi**, sur les montants exacts après correction :
  - 95 % ou plus : on construit T-04 comme prévu.
  - De 80 à 95 % : on construit, et chaque montant est confirmé par le commerçant.
  - Moins de 80 % : on arrête de compter sur l'OCR seul, et on revoit D-007 (par exemple un cahier à cases, ou une saisie assistée).
- **À taux égal** : on prend le moteur qui invente le moins de montants.
- **Pourquoi fixer avant** : pour ne pas ajuster la barre au résultat obtenu.

## D-030 : Corriger les lettres prises pour des chiffres
- **Date** : 26/12/2026
- **Statut** : Proposée pour T-04, à confirmer sur de vraies pages
- **Constat** : sur l'écriture la plus dure, l'OCR lit `s00` pour 500 et `4s oo0` pour 45 000.
- **Quoi** : o, s, l et i deviennent 0, 5 et 1, uniquement dans un groupe qui contient déjà un chiffre, ou pour trois « o » juste après un nombre. Règle fixe, sans IA.
- **Risque mesuré** : avec PP-OCRv5, les montants inventés passent de 1 à 3. Avec PP-OCRv6 petit ils restent à 0, avec Tesseract à 8.
- **Conséquence pour T-04** : un montant corrigé doit être signalé comme douteux, jamais accepté en silence.

## D-031 : Le token reçu ne choisit pas le coût du calcul
- **Date** : 26/12/2026
- **Statut** : Acceptée (T-10, E-009). **Obsolète depuis le 27/12/2026**, remplacée par D-049
- **Quoi** : seuls les tokens portant exactement nos réglages Argon2 sont vérifiés. Les autres reçoivent `match_found: false`, comme un token abîmé.
- **Écarté** : fixer des maximums de temps et de mémoire. Plus souple, mais inutile tant que l'API crée tous ses tokens avec les mêmes réglages.
- **Conséquence** : pour changer ces réglages un jour, il faudra accepter les anciens et les nouveaux pendant la transition.

## D-032 : Une seule fonction traduit les erreurs d'analyse
- **Date** : 26/12/2026
- **Statut** : Acceptée (T-07)
- **Quoi** : `analyser_image` valide, analyse et choisit le code d'erreur pour les trois routes visage. Elle reste dans `face.py`.
- **BLE001 actif** : attraper toutes les erreurs reste permis si on en relance une autre, pas pour continuer en silence. `verify_token` nomme donc les erreurs qu'il attend.
- **Seul changement** : une panne imprévue pendant la vérification donne maintenant une erreur 422, au lieu de `match_found: false` qui laissait croire à un autre visage.

## D-033 : Dépendances web récentes, modèle de visage inchangé
- **Date** : 26/12/2026
- **Statut** : Acceptée (T-11, E-010)
- **Quoi** : fastapi, starlette, python-multipart, pydantic, python-dotenv et pytest passent à des versions sans faille connue. insightface, onnxruntime, numpy et opencv ne bougent pas.
- **Pourquoi figer aussi starlette et pillow** : ils venaient d'autres bibliothèques, sans être déclarés, et personne ne suivait leur version.
- **Écarts constatés** : les erreurs 422 de champ manquant n'ont plus de lien `url` vers la documentation de pydantic. OpenAPI décrit un peu plus précisément les fichiers et ces erreurs. Tout le reste est identique sur 36 cas.
- **Nouvelle dépendance indirecte** : `opentelemetry-api`, demandée par fastapi. L'API n'installe rien qui envoie des mesures ailleurs.

## D-034 : Nettoyer les images reçues plutôt que les refuser
- **Date** : 26/12/2026
- **Statut** : Acceptée, à faire en T-11 phase 2
- **Quoi** : l'API lit le vrai format sans croire l'extension, puis réécrit l'image à partir de ses pixels, sans métadonnées ni contenu ajouté.
- **Exception** : une image géante est refusée, car l'ouvrir est le danger.
- **Compression** : la photo gardée sera réduite au maximum sans perdre de montant. Le réglage final se fera avec le banc OCR sur de vraies photos.

## D-035 : Copie propre pour la photo du cahier, pas pour le visage
- **Date** : 26/12/2026
- **Statut** : Acceptée, précise D-034
- **Quoi** : toutes les images sont contrôlées. `copier_proprement` est prête pour la photo du cahier (T-05), mais les routes visage ne l'appellent pas.
- **Pourquoi** : la photo du visage n'est jamais gardée, et le décodeur ne transmet au modèle que des pixels. La copie sans perte donne exactement la même empreinte, mais coûte environ 2 s de plus pour 12 mégapixels.
- **WebP 50 écarté pour le visage** : l'empreinte change (similarité 0,96), donc `/face/match` échouerait (E-001).
- **Couleurs** : le profil de couleur est supprimé sans conversion, donc une photo de téléphone récent peut paraître un peu plus terne. Sans effet attendu sur la lecture des montants, à vérifier sur de vraies photos.
- **Réglage de départ** : WebP 50, dimensions gardées, à confirmer en T-02.

## D-036 : Limites contre les envois massifs
- **Date** : 26/12/2026
- **Statut** : Acceptée (T-11, F-08). Débit et partage de la file remplacés par D-039 le 26/12/2026, car plusieurs personnes partagent souvent une adresse
- **Débit** : 30 demandes par minute et par adresse, puis 429. Refusé avant de lire le contenu. Tout est compté sauf `/` et `/health`, donc une nouvelle route est protégée d'office.
- **File** : une analyse en cours et 20 en attente, puis 503. Une demande garde sa place jusqu'au bout, donc une demande acceptée n'est jamais abandonnée en route.
- **IPv6** : un réseau /64 compte pour un seul appelant, car un abonné en reçoit un entier.
- **Compteurs en mémoire** (`limits`, MIT) : remis à zéro au redémarrage, et propres à chaque processus. Il faudra un stockage commun pour plusieurs serveurs.
- **Limite connue 1** : une seule adresse peut encore remplir la file, car 30 dépasse 21. Mesuré : 45 envois d'un coup occupent la file 17 s.
- **Limite connue 2** : des commerçants derrière la même adresse (Wi-Fi partagé, certains réseaux mobiles) partagent les 30 demandes. Une limite par compte règlera les deux (F-07).
- **À prévoir à la mise en ligne** : derrière un proxy, tout le monde aurait l'adresse du proxy. Il faudra alors déclarer ce proxy, et lui seul, comme fiable.

## D-037 : Identifier l'appareil et la demande, pas seulement l'adresse
- **Date** : 26/12/2026
- **Statut** : Acceptée le 26/12/2026 (demande de Jorgo), à faire en T-12 et T-05. Remplacera la partie « débit » de D-036
- **Pourquoi** : plusieurs personnes partagent souvent une adresse (Wi-Fi, réseau mobile, proxy). Vérifié avec Docker : tous les appels faits depuis la machine arrivent avec la même adresse interne.
- **`X-Request-ID`** : numéro unique créé par l'API pour chaque demande, renvoyé dans la réponse et écrit dans les journaux.
- **`X-Device-ID`** : numéro aléatoire donné et signé par l'API au premier lancement de l'application. Jamais le numéro de série du téléphone. Sans signature, il suffirait d'en inventer un nouveau à chaque appel, comme pour E-015.
- **Limites** : 30 demandes par minute et 3 places dans la file par appareil. L'adresse reste un filet large (300 par minute), et limite la création d'appareils. Sans appareil déclaré : règle actuelle.
- **`Idempotency-Key`** : un envoi répété après une coupure rend la première réponse, sans enregistrer la vente deux fois. Même clé avec un autre contenu : refus. Demande un stockage, donc avec T-05.
- **Parcours** : étapes franchies et point d'abandon, par appareil. L'API voit ses propres étapes ; les écrans devront être signalés par l'application. Jamais de nom, montant, photo, âge ni genre. Durée de conservation à fixer.
- **Limite** : un appareil n'est pas une personne. Un téléphone partagé demande des comptes (F-07).
- **À corriger en même temps** : les journaux écrivent aujourd'hui l'âge et le genre estimés. Reliés à un appareil, ils décriraient une personne.

## D-038 : Forme et durée de vie du numéro d'appareil
- **Date** : 26/12/2026
- **Statut** : Acceptée (T-12 phase 2), précise D-037
- **Forme** : `a1.<hasard>.<signature>`. `a1` est la version, pour pouvoir changer de format un jour.
- **Clé** : tirée de `VISION_SECRET_PART1`. Changer ce secret rend tous les numéros faux : chaque application en redemande un, sans perte de donnée.
- **Pas de date de fin, pas de blocage individuel** : l'API ne garde aucune liste. À revoir quand il y aura une base de données (T-05).
- **`POST /appareils` accepte un numéro faux** : sinon une application au numéro périmé resterait bloquée.
- **Réinstaller l'application donne un nouveau numéro** : le suivi repart de zéro, et c'est voulu pour la vie privée.

## D-039 : Limites par appareil, avec un filet par adresse
- **Date** : 26/12/2026
- **Statut** : Acceptée (T-12 phase 3), remplace en partie D-036
- **Par appareil** : 30 demandes par minute et 3 places dans la file. Changer d'adresse ne remet rien à zéro.
- **Sans numéro d'appareil** : les mêmes limites, partagées par toute l'adresse.
- **Par adresse, tous appareils compris** : 300 demandes par minute, 15 places sur 21, 20 nouveaux appareils par heure. Une adresse laisse donc toujours 6 places aux autres.
- **Ordre des contrôles** : total de l'adresse, création, numéro d'appareil, débit de l'appelant, taille, contenu. Les numéros faux comptent dans le total de l'adresse.
- **Mesure** : un abuseur avec 20 appareils, 25 s sans pause. Il obtient 19 analyses et 2 498 refus. Un appareil honnête à une autre adresse reçoit ses 7 réponses, la première en 12 s, les autres en 0,6 à 2,3 s.
- **Limites connues** : un abuseur avec beaucoup d'adresses peut remplir la file. Derrière un proxy non déclaré, tout le monde partagerait les 15 places. Un appareil ne peut pas envoyer plus de 3 photos à la fois : l'application devra attendre la réponse avant d'envoyer la suite.

## D-040 : Accès au cahier par une clé, sans compte pour l'instant
- **Date** : 26/12/2026
- **Statut** : Acceptée le 26/12/2026, avec un code de secours. Module en pause (D-042)
- **Quoi** : créer un cahier donne une clé au hasard, montrée une seule fois. L'API n'en garde que l'empreinte.
- **Pour** : gratuit, sans SMS ni mot de passe faible, et suffisant pour interdire le cahier d'un autre (F-07).
- **Code de secours** : montré à la création, à noter sur papier. L'utiliser donne une nouvelle clé et bloque l'ancienne, donc un téléphone volé n'ouvre plus le cahier.
- **Contre** : téléphone et code perdus, cahier perdu. Un téléphone partagé partage aussi le cahier.
- **Écarté pour l'instant** : compte avec numéro de téléphone, car le vérifier demande des SMS payants (D-010).

## D-041 : SQLite pour commencer, avec un historique vérifiable
- **Date** : 26/12/2026
- **Statut** : Acceptée le 26/12/2026. Module en pause (D-042)
- **Quoi** : un fichier SQLite, par SQLAlchemy 2.1 et Alembic 1.20 (MIT). La base refuse toute modification d'une écriture, et chaque écriture porte l'empreinte de la précédente.
- **Vérifié** : UPDATE et DELETE bloqués. `INSERT OR REPLACE` passait, bloqué par un contrôle du numéro. 20 envois simultanés avec la même clé donnent une seule vente.
- **Limite** : un seul serveur. Rouvrir quand il en faudra plusieurs.
- **Vie privée** : une écriture ne s'efface pas seule. Le propriétaire peut supprimer son cahier entier. Effacer le nom d'un seul client reste à décider.

## D-042 : La reconnaissance de visage passe avant le cahier
- **Date** : 26/12/2026
- **Statut** : Acceptée (demande de Jorgo), remplace l'ordre de D-003
- **Quoi** : 1) reconnaissance de visage réparée, 2) preuve de vie, 3) cahier.
- **Pourquoi** : la reconnaissance est l'idée principale du projet, et elle ne reconnaît aujourd'hui qu'un fichier identique (E-001).
- **Cahier en pause** : rien n'est effacé. T-02, T-04, T-05 et le reste de T-06 reprendront sur demande. Le plan de T-05 est validé.

## D-043 : Retirer l'âge, le genre et `/face/extract`
- **Date** : 26/12/2026
- **Statut** : Acceptée (validée par Jorgo le 26/12/2026)
- **Pourquoi** : l'âge et le genre viennent de `buffalo_l`, interdit en usage commercial (D-008). Ils ne servent pas à reconnaître. Sans eux, `/face/extract` ne renverrait plus que l'empreinte brute.
- **Conséquence** : rupture de l'API, sans effet aujourd'hui car rien n'est en ligne.

## D-044 : Barres de précision de la reconnaissance
- **Date** : 26/12/2026
- **Statut** : Acceptée (validée par Jorgo le 26/12/2026, avant la mesure)
- **Quoi** : une autre personne acceptée 1 fois sur 1 000 au plus, et la bonne personne refusée 5 fois sur 100 au plus.
- **Visages africains** : résultats donnés à part. Une étude de 2019 trouve environ deux fois plus d'erreurs sur ces visages. Aucun chiffre ne sera annoncé avant de les avoir mesurés avec des volontaires.

## D-045 : Biométrie et loi béninoise
- **Date** : 26/12/2026
- **Statut** : Point d'attention, à confirmer avec un juriste
- **Constat** : loi 2017-20, article 394 : traitement des données biométriques interdit sauf exceptions, dont le consentement explicite. Article 407 : autorisation préalable de l'Autorité de protection des données.
- **Limite** : loi révisée fin 2020, version révisée non lue. Le texte lu est un document scanné.
- **Conséquence** : rien n'empêche de développer. À régler avant toute mise en ligne avec de vrais utilisateurs.

## D-046 : SFace, avec un seuil de 0,40
- **Date** : 27/12/2026
- **Statut** : Acceptée (choix prévu par le plan de T-13)
- **Quoi** : YuNet trouve le visage, SFace le compare. Même personne à partir de 0,40.
- **Pourquoi SFace** : précision équivalente à AuraFace sur les mêmes 840 personnes, mais environ 17 fois plus rapide et 3 fois moins de mémoire. Aucune dépendance en plus.
- **Pourquoi 0,40** : à 0,363, l'erreur est juste sous la barre et la dépasse sur certains groupes. À 0,40, une autre personne est acceptée 1 fois sur 4 300 environ et la bonne personne refusée 1,7 fois sur 100. Les barres de D-044 sont tenues avec de la marge.
- **Limite 1, visages africains** : non mesurés. LFW les représente mal. Le seuil sera revérifié avec des volontaires.
- **Limite 2, photos d'entraînement** : le fichier est sous Apache-2.0, mais OpenCV ne dit pas sur quelles photos il a été entraîné. L'article d'origine cite CASIA-WebFace, VGGFace2 et MS-Celeb-1M, sans que rien confirme que ce fichier en vienne. À éclaircir avant un usage commercial.
- **Repli** : AuraFace, dont les auteurs disent avoir utilisé des données permises en usage commercial.
- **Détails** : `bancs/visage/README.md`

## D-047 : Un seul visage, assez grand et assez net
- **Date** : 27/12/2026
- **Statut** : Acceptée (prévue par le plan de T-13)
- **Quoi** : refus de plusieurs visages, d'un visage de moins de 40 pixels de large, ou trop flou.
- **Pourquoi plusieurs visages** : avant, le premier trouvé était pris. On pouvait enregistrer ou reconnaître la mauvaise personne. Un passant au fond compte aussi : il faut recadrer.
- **Pourquoi le flou** : deux inconnus flous se ressemblent. Jusqu'à 3 % passaient pour la même personne, contre 0,02 % avec des photos nettes.
- **Lumière** : la netteté est calculée par rapport au contraste, pour ne pas refuser une photo sombre mais nette.
- **Limite** : réglé sur des photos publiques. À revérifier avec les volontaires.
- **Détails** : `bancs/visage/README.md`

## D-048 : Modèles vérifiés au démarrage, jamais téléchargés par l'API
- **Date** : 27/12/2026
- **Statut** : Acceptée (prévue par le plan de T-13)
- **Quoi** : `python -m services.modeles` télécharge et vérifie les fichiers. L'image Docker les contient. L'API refuse de démarrer si un fichier manque ou a changé.
- **Pourquoi** : un modèle remplacé en cachette pourrait accepter n'importe qui, et la première demande n'attend plus un téléchargement.
- **Conséquence** : `insightface` retiré, `onnxruntime` réservé au banc. Image Docker de 712 Mo au lieu de 1,78 Go.

## D-049 : Token = empreinte chiffrée, comparée par ressemblance
- **Date** : 27/12/2026
- **Statut** : Acceptée (prévue par le plan de T-13), détaille D-002 et remplace D-001 et D-031
- **Quoi** : AES-256-GCM avec `cryptography` (Apache-2.0 ou BSD). Le token porte la version, le modèle et un repère de clé. `/face/match` déchiffre, compare au seuil de D-046, et répond oui ou non.
- **Clé** : `VISAGE_CLE`, réservée à cet usage, 32 octets au hasard, obligatoire même en développement. `VISAGE_CLES_ANCIENNES` lit encore les anciens tokens pendant un changement. `VISION_SECRET_PART2` ne sert plus à rien et disparaît.
- **Ce qu'on perd** : l'empreinte n'est plus irréversible. Avec la clé **et** les tokens, on la retrouve. La clé ne doit donc jamais être dans la même base.
- **Clé perdue** : tous les tokens sont perdus, il faut reprendre une photo de chaque personne.
- **Ressemblance exacte** : jamais renvoyée. Elle aiderait à fabriquer un faux visage, essai après essai.
- **Token non lié à une personne** : l'API ne sait pas à qui il appartient. L'application doit empêcher de l'échanger dans sa base.
- **Rupture de l'API** : `INVALID_TOKEN` (400) remplace `INVALID_TOKEN_FORMAT`. Un token abîmé recevait `match_found: false`, il reçoit maintenant cette erreur. `HASHING_FAILED` et `TOKEN_VERIFICATION_FAILED` retirés. Les anciens tokens Argon2 sont refusés, aucun n'est utilisé.

## D-050 : Preuve de vie par mouvement de la tête
- **Date** : 27/12/2026
- **Statut** : Acceptée le 27/12/2026, avec le plan de T-14. Détaillée par D-052
- **Quoi** : l'API donne 4 ordres au hasard (face, gauche, droite). L'application envoie une photo par ordre. Elles doivent suivre les ordres et montrer la même personne.
- **Pourquoi** : une photo plate qu'on incline ne tourne pas comme une tête. Aucun nouveau modèle, donc aucune licence douteuse.
- **Écarté pour l'instant** : MiniFASNet, qui repère papier et écran. Code libre, mais origine des photos d'entraînement inconnue. À reprendre en phase 3 si la mesure le justifie.
- **Limite** : n'arrête pas une vidéo, plusieurs photos sous différents angles, un masque ou une fausse caméra.

## D-051 : Barres de la preuve de vie
- **Date** : 27/12/2026
- **Statut** : Acceptée le 27/12/2026
- **Quoi** : 0 photo imprimée et 0 photo sur écran acceptées sur 60 essais chacune. Vraie personne refusée 10 fois sur 100 au plus.
- **À savoir** : 0 sur 60 prouve seulement que le taux est sous 6 % environ. Les laboratoires font 150 essais par type.
- **Vidéo sur écran** : mesurée et publiée, sans barre.

## D-052 : Défi à usage unique et sens de la tête
- **Date** : 27/12/2026
- **Statut** : Acceptée (prévue par le plan de T-14)
- **Défi** : 4 ordres, le premier de face, jamais deux fois de suite le même, et **toujours les deux côtés**. Ce dernier point manquait au plan : avec « face, gauche, face, gauche », deux photos suffisaient. Il reste 6 suites possibles.
- **Signature** : clé au hasard tirée à chaque démarrage, et non `VISION_SECRET_PART1` comme prévu. La liste des défis utilisés est en mémoire : après un redémarrage, un défi déjà utilisé aurait pu resservir. Un défi en cours au moment d'un redémarrage est donc à redemander.
- **Une seule API à la fois**, comme pour les compteurs de débit. Avec plusieurs, il faudra une clé et une liste communes.
- **Liste pleine** : 100 000 défis en 90 secondes, puis refus. En oublier un permettrait de le rejouer.
- **Sens** : écart du nez par rapport à l'axe yeux-bouche, en largeurs d'yeux. De face jusqu'à 0,13, tourné à partir de 0,30, refusé entre les deux. Gauche et droite sont celles de la personne.
- **Mesure** : réglé sur 300 personnes de LFW, vérifié sur 300 autres. 0,81 % des photos plates inclinées sont lues comme tournées. 1 photo sur 206 trompe des deux côtés (marge 0,09 à 2,7 %) : le défi seul ne suffit pas toujours.
- **Non mesuré** : LFW ne donne pas l'angle des têtes. Le taux de vraies têtes tournées bien lues viendra des essais avec des volontaires.

## D-053 : Routes avec preuve de vie
- **Date** : 27/12/2026
- **Statut** : Acceptée (prévue par le plan de T-14)
- **Quoi** : `/face/defis`, `/face/enregistrer`, `/face/verifier`. `/face/tokenize` et `/face/match` ne changent pas, et les tokens sont les mêmes.
- **Même personne** : les 4 photos sont comparées deux à deux, puis chacune au token. Comparer seulement la photo de face laisserait un complice faire les mouvements.
- **Quand le défi est usé** : après le contrôle des fichiers et du token, qui n'apprennent rien sur le visage, et avant l'analyse. Chaque essai sur le visage coûte donc un défi.
- **Essai avec les vrais modèles** : 12 personnes de LFW, 36 bonnes personnes sur 36 acceptées, 0 autre sur 36, 0 complice sur 36. Photos choisies de face et bien tournées : ce n'est pas un taux de refus réel.
- **Tests du dépôt** : le parcours réussi utilise un modèle simulé. Aucune photo de personne réelle n'est déformée pour fabriquer une tête tournée.

## D-054 : La preuve de vie est livrée avant sa mesure réelle
- **Date** : 27/12/2026
- **Statut** : Acceptée
- **Quoi** : page de capture, protocole et calcul des taux sont prêts. Les barres de D-051 ne sont **pas encore vérifiées** : il faut de vraies personnes, des photos imprimées et des écrans.
- **MiniFASNet** : pas branché. Sans vraies attaques, impossible de savoir s'il aide. À reprendre seulement si les barres ne sont pas tenues.
- **Point à surveiller** : la mesure du sens varie d'environ 0,07 quand une photo est agrandie. Une tête tournée juste à la limite (0,30) peut être refusée, d'où la consigne d'environ 40 degrés.

## D-055 : Reprise du cahier, et protection du journal
- **Date** : 27/12/2026
- **Statut** : Acceptée. Lève la pause de D-042 : la reconnaissance et la preuve de vie sont livrées
- **Sceau** : ajouté au plan. Sans lui, effacer les dernières écritures ne se voyait pas, car les empreintes restantes sont justes.
- **Clé des empreintes** : tirée de `VISION_SECRET_PART1`, pour ne pas demander un troisième secret. Conséquence : il ne doit plus changer une fois des cahiers créés.
- **Suppression** : un cahier entier seulement. Ses données sont vraiment effacées du fichier, pas seulement masquées.
- **Non détecté** : le fichier entier remplacé par une ancienne copie.

## D-056 : Accès au cahier et envois répétés
- **Date** : 27/12/2026
- **Statut** : Acceptée (précise D-040)
- **Secrets** : clé de 43 caractères, code de secours de 20 caractères sans lettres confondues. L'API n'en garde que l'empreinte.
- **Le code de secours reste valable après usage**. S'il changeait à chaque fois, une réponse perdue sur le réseau ferait perdre le cahier. On peut en demander un nouveau avec la clé.
- **Refus** : 404 identique pour un cahier absent et un cahier interdit.
- **Limites** : 20 cahiers créés et 10 essais de code par heure et par adresse. Compter par cahier aurait permis à un inconnu de bloquer le propriétaire.
- **`Idempotency-Key`** : exigée pour ce qui touche aux comptes. Pas pour créer un cahier ou changer une clé, car il faudrait garder ces secrets en clair pour répondre pareil.
- **Taille** : 256 Ko au plus hors photos, réponse 413 `REQUEST_TOO_LARGE`.

## D-057 : Saisir, valider et lire un cahier
- **Date** : 27/12/2026
- **Statut** : Acceptée
- **Noms des champs en français** dans les réponses du cahier (`cle`, `code_secours`, `lignes`). Les codes d'erreur restent en anglais, comme pour le visage.
- **Version de page** : valider ou modifier exige la version affichée. Si la page a changé entre-temps, réponse 409 et rien n'est enregistré.
- **Limites** : 100 lignes par page, 100 pages en attente, 20 000 écritures par cahier. Relire 20 000 écritures prend 1,3 s, car toute la chaîne est vérifiée à chaque lecture.
- **Heure** : celle du serveur, dans `FUSEAU` (Bénin par défaut). Jamais celle du téléphone.
- **Refus 422** : ils nomment le champ en cause sans répéter ce qui a été envoyé, car c'est souvent un nom ou un montant.
- **Export** : une cellule qui ressemble à une formule est précédée d'une apostrophe. Un client nommé « =… » s'affiche donc avec cette apostrophe.

## D-058 : Suivi du parcours avec accord
- **Date** : 27/12/2026
- **Statut** : Acceptée (précise D-037)
- **Accord** : en-tête `X-Suivi-Parcours: oui` sur chaque demande. L'API ne retient donc pas qui a accepté. `DELETE /parcours` efface tout pour l'appareil.
- **Conservation** : 90 jours, réglable avec `PARCOURS_JOURS`. L'effacement se fait à la première demande de chaque jour.
- **Repère à part** : différent de celui des écritures du cahier, et heure arrondie à la minute. Sinon la base relierait un parcours à un cahier.
- **Pas bloquant** : l'étape est notée après la réponse. Une panne du suivi laisse la vente passer et s'écrit dans les journaux.
- **Plafond** : 5 000 étapes par appareil, pour ne pas remplir le disque.
- **Rapport** : en ligne de commande, jamais par une route.

## D-059 : Lire la photo dès maintenant, avec confirmation de chaque somme
- **Date** : 27/12/2026
- **Statut** : Acceptée (demande de Jorgo d'aller jusqu'au bout). D-007 et D-029 restent à trancher sur de vraies photos
- **Pourquoi sans attendre** : tout le parcours est prêt et essayé. Seul le choix du moteur dépend des vraies photos, et il tient dans un fichier.
- **Règle M-14** : chaque somme lue exige un accord, même si la ligne est juste. C'est la règle la plus prudente de D-029.
- **Moteur** : PP-OCRv6 petit. Libre (Apache-2.0), 31 Mo, environ 4 s par page, sur le serveur, sans service extérieur.
- **Résultat sur les 6 pages artificielles** : 93 sommes justes, 6 déclarées illisibles, 0 fausse. **Ce ne sont pas de vraies écritures** : ne rien en conclure pour un vrai cahier.
- **Limites vues** : une ligne entière non trouvée sur la page la plus dure, et des accents perdus (« maïs » lu « mais »). L'application doit donc montrer la photo à côté du résultat.
- **Photo jamais gardée** : seulement le texte lu, effacé à la validation, et l'empreinte du fichier.
- **Flou** : signalé, pas refusé. Une photo sombre n'est pas signalée, car le moteur la lit bien.
- **OpenCV** : variante « headless », même version. RapidOCR l'exige, et l'image Docker n'a plus besoin de bibliothèques graphiques.

## D-060 : Doublons repérés par le contenu
- **Date** : 27/12/2026
- **Statut** : Acceptée (F-01, F-02)
- **Même fichier** : refus 409, avec la page déjà créée. Jeter cette page permet de renvoyer la photo.
- **Même page rephotographiée ou saisie deux fois** : raison `deja_saisie`, à accepter pour valider. Au moins la moitié des lignes doivent avoir le même client, la même somme et une date qui ne contredit pas.
- **Pas de comparaison d'images** : il faudrait garder la photo, et deux pages d'un même cahier se ressemblent trop.
- **Limite** : un commerçant qui revend exactement la même chose au même client le même jour verra l'alerte. Il l'accepte.
- **Noms proches** : « Kofi » propose « Koffi » s'il est le seul à une lettre près. Rien pour les noms de trois lettres, comme Awa.

## D-061 : Page du cahier servie par l'API
- **Date** : 27/12/2026
- **Statut** : Acceptée (demande de Jorgo d'aller jusqu'au bout)
- **Adresse** : `/application/`, la même que l'API. Aucun autre site ne peut donc l'appeler avec la clé (pas de CORS).
- **Sans bibliothèque** : du JavaScript simple, rien à installer ni à construire, léger sur un réseau lent.
- **Clé dans le téléphone** (`localStorage`) : un script glissé dans la page pourrait la lire. D'où une règle stricte (`Content-Security-Policy`) qui refuse tout script venu d'ailleurs, et aucun texte inséré comme du HTML.
- **Code de secours seul** : `POST /cahiers/recuperation` rend l'identifiant et une nouvelle clé. L'identifiant était trop long pour un papier. Le code est tiré au hasard sur 100 bits, et 10 essais par heure sont permis : le deviner n'est pas possible.
- **Limites** : les fichiers de la page comptent seulement pour l'adresse, pas pour l'appelant.

## D-062 : Clé d'accès pour les routes du visage
- **Date** : 27/12/2026
- **Statut** : Acceptée (demande de Jorgo d'aller jusqu'au bout)
- **Pourquoi** : `/face` était ouvert à tous. N'importe qui pouvait occuper le serveur, ou comparer un token volé à des photos.
- **Règle** : `VISAGE_ACCES` contient une ou plusieurs clés. Obligatoire en production, sinon démarrage refusé, comme les autres secrets (E-004). Facultative en développement.
- **Pour qui** : les serveurs des clients, pas les téléphones. Une clé dans une application se retrouve en quelques minutes.
- **Différente des autres secrets** : la donner à un client ne lui permet ni de lire une empreinte, ni de signer un numéro d'appareil.
- **Limites** : une clé ne dit pas quel client a appelé, et retirer une clé demande de relancer l'API. Suffisant tant qu'il y a peu de clients.
- **Le cahier n'en demande pas** : chaque cahier a sa propre clé.

## D-063 : Refuser une page qui ne ressemble pas à des ventes
- **Date** : 01/01/2027
- **Statut** : Acceptée (demande de Jorgo)
- **Règle** : sans total de page, au moins une ligne sur trois doit porter un nombre, même illisible. Sinon refus `NOT_A_SALES_PAGE`, et rien n'est gardé.
- **Mesuré** : 21 % de lignes avec un nombre au plus sur 6 pages d'école et de notes, 75 % au moins sur les pages de ventes artificielles. Le seuil est entre les deux.
- **Limite** : une vraie page de ventes très mal lue peut être refusée. Le message propose de reprendre la photo ou de saisir à la main.

## D-064 : Aucun modèle de page entière dans l'API pour l'instant
- **Date** : 01/01/2027
- **Statut** : Acceptée
- **Pourquoi chercher** : le moteur actuel lit mal une écriture d'élève ou des notes prises vite.
- **Mesuré** : deux vraies pages, photo réduite à 896 points, deux processeurs, sans carte graphique.

| Modèle | Lettres fausses, notes | Lettres fausses, école | Temps par page | Mémoire |
|---|---|---|---|---|
| PP-OCRv6 petit (actuel) | 42 % | 31 % | 5 à 8 s | 0,4 Go |
| LightOn OCR 2 | **6 %** | 21 % | 128 à 168 s | 2,4 Go |
| GLM-OCR | 7 % | **21 %** | 150 s | 2,0 Go |
| PaddleOCR-VL 1.8 | 8 % | 23 % | 194 à 241 s | 2,2 Go |
| Ovis OCR 2 | 13 % | tourne en boucle | 32 à 158 s | 1,4 Go |
| Soma 1X lite | | | plus de 15 minutes, arrêté | |

- **Choix** : garder le moteur actuel. Le serveur visé a 2 processeurs et 2 Go : LightOn, GLM et Paddle n'y tiennent pas avec l'API, et Ovis n'est pas fiable.
- **À reprendre** : avec un serveur de 4 Go, LightOn en tâche de fond, deux à trois minutes par page. Il inventait encore 2 années sur la page d'école, donc le commerçant devrait toujours tout confirmer.
- **Limites** : deux pages seulement, aucune page de ventes, et Soma a tourné pendant que d'autres calculs occupaient le PC.

## D-065 : Contrôle d'identité en réunissant les briques
- **Date** : 01/01/2027
- **Statut** : Acceptée (demande de Jorgo)
- **Quoi** : `/identite/verifier` réunit la preuve de vie, la comparaison des visages et la lecture des lignes codées. Un exemple d'usage des trois axes, pas un nouveau centre du projet.
- **Lignes codées seulement** : norme mondiale, avec des chiffres de contrôle. Le texte imprimé change d'un pays à l'autre, et rien ne dit s'il est mal lu.
- **Numéro jamais corrigé** : un test sur du texte quelconque a montré qu'une correction de « O » en « 0 » pouvait valider un faux numéro.
- **Trois réponses** : seul un visage différent est un refus. Le reste peut venir d'une mauvaise photo, donc un humain regarde.
- **Deux portraits** : une pièce en porte souvent un petit en plus. Le grand est pris si l'autre fait moins de 70 % de sa largeur. Sinon refus : ce peut être la personne qui tient sa pièce.
- **Séparé de l'API** : `identite/` n'a ni web ni base, pour pouvoir l'embarquer ailleurs.
- **Mesuré** : 24 photos de pièces fictives sur 24 bien lues, floues, sombres, penchées ou à l'envers. Dans Docker avec 2 processeurs et 2 Go : environ 3 secondes de calcul par contrôle, 541 Mo au plus.
- **Limites** : une fausse pièce bien imitée passe. Aucune vraie pièce essayée, et la présence de lignes codées sur la carte béninoise reste à confirmer.
- **Loi** : numéro et visage ensemble, donc des données très sensibles. Même point à voir avec un juriste que D-045.

## D-066 : Le modèle de lecture se choisit à l'installation
- **Date** : 01/01/2027
- **Statut** : Acceptée (idée de Jorgo). Remplace le choix de D-064 pour les serveurs de 4 Go et plus.
- **Pourquoi** : ne pas limiter tout le monde au plus petit serveur. Chacun installe ce que sa machine peut porter.
- **Comment** : `python -m services.installer` lit la mémoire, les processeurs et les limites de Docker, conseille, et laisse choisir. Relancée, elle change de modèle ou complète une mise à jour.
- **Deux choix seulement** : `leger` (PP-OCRv6) et `precis` (LightOn OCR 2). Chaque modèle en plus est à tester et à entretenir.
- **Mesuré pour `precis`** : 35 montants sur 35, aucun inventé, sur deux pages de ventes en écriture simulée, contre 25 sur 35 pour `leger`. 6 % de lettres fausses sur de vraies notes, 21 % sur une vraie page d'école.
- **Dans Docker** avec 2 processeurs et 4 Go : 143 secondes par page, 1,9 Go au plus, et le visage répond en moins d'une seconde pendant ce temps.
- **En arrière-plan** : une demande de trois minutes serait coupée par un téléphone. La photo attend en mémoire, jamais sur le disque : un redémarrage la perd, et l'application la renvoie.
- **Programme lancé à chaque page** puis arrêté : quelques secondes de plus, mais 2,4 Go rendus entre deux pages, et un plantage n'arrête pas l'API.
- **Réponse sans fin refusée** : un modèle qui tourne en boucle ajouterait de fausses ventes.
- **Limites** : Linux x86_64 seulement, page droite seulement, aucune vraie page de ventes encore essayée.

## D-067 : Accepter PDF, HEIC, AVIF, TIFF et BMP pour une pièce d'identité
- **Date** : 01/01/2027
- **Statut** : Acceptée (demande de Jorgo)
- **Pourquoi** : une carte scannée arrive souvent en PDF, et un iPhone enregistre en HEIC.
- **Programme à part** : ces lecteurs sont compliqués, donc les plus attaqués. Ils tournent hors de l'API : 20 secondes de calcul et 1,5 Go au plus, aucune clé transmise. Un fichier qui les fait planter ne touche pas l'API.
- **PDF** : deux pages au plus, dessinées à la taille d'une feuille à 300 points par pouce. Scripts, liens et pièces jointes jamais ouverts.
- **Bibliothèques** : pypdfium2 (Apache-2.0 et BSD) et pi-heif (BSD, avec libheif sous LGPL). pillow-heif écarté, car il contient un codeur sous GPL.
- **Pièces seulement** : les photos du visage et du cahier gardent leurs trois formats.
- **Portrait cherché dans tous les sens** : sur un vrai scan, la face avec la photo était couchée et l'autre droite. Le portrait n'était pas trouvé.
- **Mesuré** : une vraie carte béninoise, en local et sans rien en garder. Lignes codées toutes justes (trois lignes de 30 signes) et portrait trouvé, dans les 8 formats, même très compressée, réduite de moitié ou couchée.
- **Limites** : une seule vraie carte. La ressemblance entre son portrait et une personne n'a pas été essayée.

## D-068 : Portrait cherché dans les quatre sens, puis de plus près
- **Date** : 01/01/2027
- **Statut** : Acceptée. Complète D-067, qui s'arrêtait au premier sens où un visage était vu.
- **Pourquoi** : un visage couché est parfois trouvé quand même, avec les yeux mal placés. La bonne personne était alors refusée.
- **Règle** : garder le sens où le visage est le plus sûr, puis le chercher de nouveau dans un cadre serré.
- **Mesuré** : 72 personnes de photos publiques, portrait de 25 mm sur une feuille A4 simulée. Portrait couché : 13,9 % de refus à tort avant, 0 après. Aucun inconnu accepté.
- **Limites** : scans simulés, et aucun visage africain mesuré à part.

## D-069 : Faire l'essai avec la caméra d'un téléphone
- **Date** : 01/01/2027
- **Statut** : Acceptée (la caméra du PC de Jorgo ne marche pas)
- **Quoi** : `python -m bancs.vivant.capturer --telephone` affiche un code QR. Le téléphone ouvre la page et envoie ses photos au PC par le Wi-Fi.
- **Filme-moi écarté ici** : il montre la caméra d'un autre appareil dans une page, pas dans les autres sites. Il passe aussi par des relais publics pour relier les appareils, et rien ne doit aller sur internet.
- **HTTPS** : un téléphone refuse la caméra sans lui. Le certificat est créé à chaque lancement, donc le navigateur affiche un avertissement normal.
- **Code secret** : la page n'a pas de clé d'accès. Sans le code du lien, les autres appareils du Wi-Fi sont refusés.
- **Photos lourdes réduites** à 3 000 points par la page : deux photos de carte prises au téléphone dépassent vite les 10 Mo acceptés.
- **Limites** : outil d'essai seulement, pas un moyen de publier l'API. Certains Wi-Fi publics empêchent deux appareils de se parler.

## D-070 : Guider en direct au lieu de photographier au jugé
- **Date** : 01/01/2027
- **Statut** : Acceptée (retour de Jorgo après essai sur deux téléphones)
- **Constat** : 3 essais réussis sur 15. La page photographiait quand la personne ne bougeait plus, sans savoir si la tête était bien placée, et n'expliquait l'erreur qu'à la fin.
- **Quoi** : la page envoie une image plusieurs fois par seconde à l'outil (`services/guide.py`), qui applique les mêmes limites que l'analyse finale. L'image jugée bonne est celle qui est envoyée.
- **Voix et vibration** : une personne qui tourne la tête ne voit plus l'écran. Chaque mouvement est annoncé avant, et « C'est bon » dit quand revenir. Seules les voix installées sur l'appareil servent, car les autres passent par internet.
- **Sécurité inchangée** : l'API refait tous ses contrôles. Le guide ne calcule jamais l'empreinte et ne garde rien.
- **Dans l'outil d'essai seulement** : le guide n'est pas encore une route de l'API. Il faudrait lui donner sa propre limite de débit, à faire quand la page aura convaincu.
- **Netteté inchangée** : l'outil affiche sa mesure dans le terminal. Elle dira si la limite est trop stricte pour certains téléphones.

## D-071 : Le guidage en direct devient une route de l'API
- **Date** : 01/01/2027
- **Statut** : Acceptée (demande de Jorgo). Remplace « dans l'outil d'essai seulement » de D-070.
- **Pourquoi** : toute application qui utilise la preuve de vie en a besoin, pas seulement notre page d'essai.
- **Compteurs à part** : plusieurs images par seconde useraient en quelques secondes les 30 demandes par minute, et bloqueraient le défi.
- **Coût mesuré** : 84 ms de processeur par image, sur un PC portable. Environ 300 ms par seconde et par personne qui se filme.
- **Taille inchangée** : chercher le visage dans une image plus petite serait plus rapide, mais l'avis pourrait différer de l'analyse finale.
- **Journaux** : une image bien jugée n'écrit rien en temps normal. En mode DEBUG, sa netteté et la taille du visage, jamais l'image.
- **Limites** : une seule analyse à la fois par défaut. Pendant un contrôle de carte (2 à 3 secondes), le guidage des autres personnes attend.

## D-072 : Laisser choisir la caméra arrière
- **Date** : 01/01/2027
- **Statut** : Acceptée (demande de Jorgo)
- **Pourquoi** : sur un téléphone simple, la caméra avant donne beaucoup d'images floues. La caméra arrière est souvent meilleure. La limite de netteté, elle, ne baisse pas : deux inconnus flous se ressemblent.
- **Sans écran** : la personne ne le voit plus. La voix dit tout, plus souvent, et annonce la fin. Sans voix française sur le téléphone, la page conseille de se faire aider.
- **Sans miroir** : l'image est montrée telle quelle, donc la flèche et l'arc changent de côté.
- **Conseil automatique** : après environ 10 secondes d'images floues, la page propose la caméra arrière.
- **Limites** : pas encore essayée sur un vrai téléphone. La caméra arrière sert aussi à filmer quelqu'un d'autre : la preuve de vie dit qu'une personne est présente, pas qu'elle est d'accord.

## D-073 : Comparer au visage de face, et garder l'image la plus nette
- **Date** : 01/01/2027
- **Statut** : Acceptée. Remplace « comparées deux à deux » de D-053.
- **Gauche contre droite retirée** : sur 24 personnes de photos publiques, 5,7 % de refus à tort avant, 3,4 % après. Une autre personne qui tourne la tête à la place de la première : 0 acceptée sur 40 000 essais, avant comme après.
- **Plus nette de trois images** : la première image acceptable est souvent prise pendant le mouvement. Refus à tort par comparaison : 2 à 2,5 % pour une photo à peine nette, 0 à 0,4 % pour une photo bien nette. `/face/guide` donne donc la netteté (`sharpness`).
- **Journal de développement** : la ressemblance la plus faible d'un défi est notée en mode DEBUG, pour comprendre un refus. Jamais en production, ni dans une réponse.
- **Limites** : 24 personnes seulement ont des photos des trois sens, prises à des jours différents. Peu de visages africains.

## D-074 : Netteté mesurée par zones
- **Date** : 01/01/2027
- **Statut** : Acceptée. Remplace la mesure de D-047, pas la règle : un visage flou reste refusé.
- **Quoi** : le centre du visage est coupé en 25 zones. Chacune compare ses détails fins à son propre contraste. La zone du milieu décide.
- **Comparé à cinq autres mesures** sur 612 photos publiques, nettes, sombres, éclairées de côté ou à contre-jour.
- **Plus stricte sur le vrai flou** : un flou de 2 pixels est refusé 91 fois sur 100 au lieu de 69.
- **S'applique aussi** au portrait d'une pièce d'identité.
- **Limites** : lumière de côté simulée. Mesures dans `bancs/visage/README.md`.

## D-075 : Un peu moins de ressemblance demandée à une tête tournée
- **Date** : 01/01/2027
- **Statut** : Acceptée. Complète D-046 et D-073.
- **Quoi** : 0,35 entre une photo tournée et une photo de face, ou le token. Deux photos de face, ou du même côté : toujours 0,40.
- **Mesuré** sur des photos publiques, 40 000 défis tirés au hasard parmi 130 personnes :

| Limite pour une tête tournée | Bonne personne refusée (vérification) | Complice accepté (enregistrement) | Complice accepté (vérification) |
|---|---|---|---|
| 0,40 (avant) | 6,0 % | 0,003 % | 0,003 % |
| **0,35** | **2,7 %** | **0,030 %** | **0,013 %** |
| 0,30 | 2,7 % | 0,178 % | 0,093 % |

- **Complice** : quelqu'un qui montre la photo d'une autre personne de face, puis tourne sa propre tête. À 0,35, environ 1 sur 3 300 à l'enregistrement, proche du risque déjà accepté en D-046. Plus bas, le risque monte sans gain.
- **Inconnu seul devant la caméra** : 0 accepté sur 40 000.
- **Pièce d'identité** : inchangée, un doute va à un humain.
- **Essayé et écarté** : corriger la lumière, ajouter l'image en miroir, comparer à la moyenne des photos de face. Pas de gain net.
- **Limites** : avec une forte lumière de côté, simulée, deux inconnus se ressemblent plus : environ 1 comparaison sur 100 dépasse 0,40, contre 1 sur 2 000. Peu de visages africains.

## D-076 : Un mouvement a un temps limité et doit être confirmé
- **Date** : 01/01/2027
- **Statut** : Acceptée (demande de Jorgo : la page ne doit pas tourner sans fin)
- **Quoi** : 20 secondes par côté, deux images d'accord, et arrêt 5 secondes avant la fin du défi. La page éteint la caméra, le dit à voix haute et propose de recommencer.
- **Dans la page, pas dans l'API** : l'API ne reçoit que quatre photos. Une autre application doit faire pareil, c'est écrit dans `/face/guide`.
- **Essayé et écarté** : reconnaître une image plate à la position du nez, ou à la largeur du visage. Les vraies têtes et les images se mélangent trop.
- **Limites** : ralentit un tricheur, ne l'arrête pas. Il peut recommencer, ou montrer une vidéo. Les barres de D-051 restent à mesurer.

## D-077 : Le résultat d'une vérification est noté en développement
- **Date** : 01/01/2027
- **Statut** : Acceptée (demande de Jorgo)
- **Quoi** : en mode DEBUG, le journal écrit `Personne comparée` avec oui ou non et la ressemblance la plus faible, et l'avancement du mouvement pour chaque image jugée. Jamais en production, ni dans une réponse.
