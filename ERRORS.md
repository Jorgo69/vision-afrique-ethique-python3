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
- **Statut** : ouvert (module 2)

## E-002 : la suite de tests ne démarre pas
- **Constat (26/12/2026)** : `ImportError` sur `load_insightface_model` dans `tests/conftest.py`.
- **Cause** : fonction supprimée lors du passage au chargement différé, tests non relancés.
- **Leçon** : aucune fusion sans suite verte.
- **Correction (26/12/2026)** : modèle chargé à la demande, seulement pour les tests qui le demandent.
- **Statut** : corrigé (T-01, phase 1)

## E-003 : le README promet ce qui n'existe pas
- **Constat (26/12/2026)** : rate limiting absent du code, fichiers LICENSE et CONTRIBUTING absents, « 15 tests passent » faux.
- **Statut** : ouvert (T-01)

## E-004 : secrets par défaut utilisés en silence
- **Constat (26/12/2026)** : sans `.env`, l'API démarre avec des secrets écrits dans `core/config.py`, visibles dans le dépôt public.
- **Risque** : des tokens de production protégés par un secret connu de tous.
- **Correction prévue** : refuser de démarrer hors développement si les secrets manquent (T-08).
- **Statut** : ouvert
