---
objective: "L'API reconnaît une même personne sur deux photos différentes, avec un taux d'erreur mesuré, des modèles libres et des empreintes chiffrées."
status: in-progress
---

# Plan: T-13 Reconnaître une personne, pas un fichier

## Overview

| Field      | Value |
| ---------- | ----- |
| **Goal**   | Corriger E-001 et E-006, et remplacer le modèle interdit en usage commercial |
| **Source** | `DECISIONS.md` (D-002, D-008, D-010, D-042), `ERRORS.md` (E-001, E-006) |

## Phases

| #   | Phase | File |
| --- | ----- | ---- |
| 1   | Mesurer et choisir le modèle | [`phase-1.md`](./phase-1.md) |
| 2   | Nouveau moteur de visage | [`phase-2.md`](./phase-2.md) |
| 3   | Empreinte chiffrée et comparaison par ressemblance | [`phase-3.md`](./phase-3.md) |

## Resources

| Source | Verified |
| ------ | -------- |
| https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface | Licence Apache-2.0, 99,40 % sur LFW selon ses auteurs, données d'entraînement non citées sur la page |
| https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet | Licence MIT |
| https://huggingface.co/fal/AuraFace-v1 | Apache-2.0, entraîné sur des données commerciales selon ses auteurs, 99,65 % sur LFW. Ils préviennent que toutes les origines ne sont pas bien couvertes. Le dépôt contient aussi des fichiers qui portent les noms de ceux d'InsightFace : ne prendre que `glintr100.onnx` |
| https://openaccess.thecvf.com/content_ICCV_2019/papers/Wang_Racial_Faces_in_the_Wild_Reducing_Racial_Bias_by_Information_ICCV_2019_paper.pdf | Environ deux fois plus d'erreurs sur les visages africains que sur les visages caucasiens, pour les systèmes testés en 2019 |
| https://sgg.gouv.bj/doc/loi-2017-20/download | Bénin, article 394 : biométrie interdite sauf exceptions, dont le consentement explicite. Article 407 : autorisation préalable de l'Autorité. Loi révisée en 2020, version révisée non lue |

## Decisions

| Decision | Why |
| -------- | --- |
| Comparer SFace et AuraFace avant de choisir | Essai du 26/12/2026 sur 4 visages : les deux séparent bien. SFace : 31 ms, 429 Mo. AuraFace : 206 ms, 943 Mo. Quatre visages ne suffisent pas pour choisir |
| Fixer les taux d'erreur acceptés avant de mesurer | Pour ne pas ajuster la barre au résultat, comme en D-029 |
| Retirer l'âge et le genre | Ils viennent du modèle interdit en usage commercial, ne servent pas à reconnaître, et décrivent une personne |
| Retirer `/face/extract` | Sans âge ni genre, elle ne donnerait plus que l'empreinte brute, justement ce qu'il faut protéger |
| L'empreinte chiffrée reste dans le token, rien n'est stocké par l'API | Même usage qu'aujourd'hui pour l'application, et aucune base de visages à voler chez nous |
| Vérifier une personne (1 contre 1), sans chercher qui elle est parmi d'autres | Une recherche demande une base de visages et multiplie les erreurs. À décider séparément |
