"""
Texte de présentation affiché en tête de la documentation de l'API.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 23:11
@ Description: Présentation, démarrage rapide et consignes de sécurité

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:02

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 16:16
"""
DESCRIPTION = """
## API de Reconnaissance Faciale Privacy-First

**FaceAuth** est un moteur de reconnaissance faciale open source conçu pour :

- ✅ **Protéger la vie privée** : Aucune image ni empreinte conservée après traitement
- ✅ **Sécuriser les données** : Empreintes chiffrées, illisibles sans la clé du serveur
- ✅ **Faciliter l'intégration** : API REST simple et bien documentée
- ✅ **Open Source** : Code transparent, auditable par tous

---

> ⚠️ **Limites** : `/face/tokenize` et `/face/match` acceptent la photo d'une photo. `/face/enregistrer` et `/face/verifier` l'arrêtent, mais pas une vidéo ni un masque. **Ne pas s'en servir seul pour un paiement, une authentification ou un contrôle d'accès.** Sur des photos publiques, la bonne personne est refusée 1,7 fois sur 100 et un inconnu accepté 1 fois sur 4 300 environ. **Pas encore mesuré sur des visages africains**, où les erreurs peuvent être plus fréquentes.

---

### 🚀 Démarrage Rapide

**Workflow en 3 étapes :**

1. **Enregistrement** : Avec l'accord de la personne, `POST /face/tokenize`
2. **Stockage** : Sauvegarder le token en base de données
3. **Comparaison** : `POST /face/match`, avec une autre photo et les limites ci-dessus

---

### 📖 Documentation

- [Guide API complet](https://github.com/Jorgo69/vision-afrique-ethique-python3/blob/dev/docs/api/API.md)
- [Code source](https://github.com/Jorgo69/vision-afrique-ethique-python3)

---

### 🔒 Sécurité

⚠️ **Important avant déploiement :**
- Gardez une copie de `VISAGE_CLE` : sans elle, tous les tokens sont perdus
- Un token est une donnée biométrique : accord explicite obligatoire, loi à vérifier avec un juriste
- Utilisez HTTPS en production
- Lancez uvicorn avec `--no-proxy-headers`, sinon la limite de débit peut être contournée
- Ne loggez JAMAIS les images

---

### 📞 Support

- **GitHub Issues** : [Signaler un bug](https://github.com/Jorgo69/vision-afrique-ethique-python3/issues)
"""

# Ordre des groupes dans la documentation
ETIQUETTES = [
    {
        "name": "Santé",
        "description": "Endpoints de vérification du statut de l'API"
    },
    {
        "name": "Appareils",
        "description": "Numéro qui distingue deux appareils derrière la même adresse"
    },
    {
        "name": "Visage",
        "description": "Création d'un token à partir d'une photo, et vérification"
    },
    {
        "name": "Preuve de vie",
        "description": "Les mêmes services, avec quatre photos qui suivent des mouvements tirés au hasard"
    },
    {
        "name": "Identité",
        "description": "Compare une pièce d'identité à la personne présente"
    },
    {
        "name": "Cahier",
        "description": "Cahier de ventes et de dettes, protégé par une clé"
    },
    {
        "name": "Parcours",
        "description": "Écrans ouverts, gardés 90 jours et seulement avec l'accord de l'utilisateur"
    }
]
