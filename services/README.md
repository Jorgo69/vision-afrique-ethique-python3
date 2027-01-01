<!--
/**
 * @ Author: Ibra Le Jorgo
 * @ Email: ibralejorgo@gmail.com
 * @ Create Time: Samedi 26 Décembre 2026 13:01
 * @ Description: Inventaire du dossier services
 */
-->

# services

**Rôle** : logique d'analyse d'image, indépendante du HTTP.

| Fichier | Rôle | Auteur | Date |
|---|---|---|---|
| `face_extractor.py` | Trouve le visage (YuNet) et calcule son empreinte (SFace) | Ibra Le Jorgo | 11/2025, modifié le 27/12/2026 |
| `guide.py` | Dit en direct ce qui manque à une image (D-070) | Ibra Le Jorgo | 01/01/2027 |
| `modeles.py` | Télécharge les modèles à l'installation, les vérifie au démarrage | Ibra Le Jorgo | 27/12/2026 |
| `choix_lecture.py` | Lecture légère ou précise : besoins, fichiers, choix gardé | Ibra Le Jorgo | 01/01/2027 |
| `installer.py` | Commande d'installation, qui s'adapte à la machine | Ibra Le Jorgo | 01/01/2027 |
| `qualite_visage.py` | Refuse plusieurs visages, un visage trop petit ou flou | Ibra Le Jorgo | 27/12/2026 |
| `portrait.py` | Portrait d'une pièce, même petit ou couché | Ibra Le Jorgo | 01/01/2027 |
| `pose.py` | Sens de la tête : de face, à gauche, à droite, ou pas assez net | Ibra Le Jorgo | 27/12/2026 |
| `defi.py` | Défi de la preuve de vie : ordres au hasard, signés, à usage unique | Ibra Le Jorgo | 27/12/2026 |
| `preuve_de_vie.py` | Photos conformes au défi, même personne partout, comparaison au token | Ibra Le Jorgo | 27/12/2026 |
| `execution.py` | Calculs lourds hors de la boucle d'événements, file d'attente limitée | Ibra Le Jorgo | 26/12/2026 |
| `suivi.py` | Numéro de demande et ligne de fin dans les journaux | Ibra Le Jorgo | 26/12/2026 |
| `appareil.py` | Crée, signe et vérifie un numéro d'appareil | Ibra Le Jorgo | 26/12/2026 |
| `debit.py` | Compteurs par appareil et par adresse | Ibra Le Jorgo | 26/12/2026 |
| `adresse.py` | Adresse d'une demande, où que l'API soit servie (E-022) | Ibra Le Jorgo | 01/01/2027 |
| `taille_requete.py` | Coupe un envoi trop gros pendant la réception | Ibra Le Jorgo | 26/12/2026 |
| `controle_image.py` | Vrai format, dimensions, passes et blocs, sans ouvrir l'image | Ibra Le Jorgo | 26/12/2026 |
| `conversion.py` | PDF, HEIC, AVIF, TIFF et BMP vers JPEG, pour les pièces d'identité | Ibra Le Jorgo | 01/01/2027 |
| `conversion_isolee.py` | Le programme à part qui ouvre ces fichiers, limité et sans secret | Ibra Le Jorgo | 01/01/2027 |
| `copie_propre.py` | Copie sans métadonnées, réduite si demandé. Sert à ouvrir les photos de cahier (T-04) | Ibra Le Jorgo | 26/12/2026 |
| `face_extractor copy.py` | Ancienne copie, conservée, hors vérifications | Ibra Le Jorgo | 11/2025 |

**Historique** : 26/12/2026, typage strict. insightface n'étant pas typé, `Visage` et `ModeleVisage` fixent ce qu'on en attend.

26/12/2026, protection contre les fichiers piégés (T-11).

**Décisions** : D-005, D-034, D-035, D-036, D-037 à D-039 dans `DECISIONS.md`.
