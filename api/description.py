"""
Texte de présentation affiché en tête de la documentation de l'API.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 23:11
@ Description: Présentation, démarrage rapide et consignes de sécurité

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 08:58
"""
DESCRIPTION = """
## API de Reconnaissance Faciale Privacy-First

**FaceAuth** est un moteur de reconnaissance faciale open source conçu pour :

- ✅ **Protéger la vie privée** : Aucune image ni empreinte conservée après traitement
- ✅ **Sécuriser les données** : Tokens cryptographiques Argon2 irréversibles
- ✅ **Faciliter l'intégration** : API REST simple et bien documentée
- ✅ **Open Source** : Code transparent, auditable par tous

---

> ⚠️ **Limite connue (E-001)** : `/face/match` ne reconnaît que le **fichier identique**. Une autre photo de la même personne, ou la même photo recompressée, est refusée. **Ne pas l'utiliser pour un paiement, une authentification ou un contrôle d'accès.** Il n'y a pas non plus de détection de vivacité.

---

### 🚀 Démarrage Rapide

**Workflow en 3 étapes :**

1. **Enregistrement** : Tokeniser un visage avec `POST /face/tokenize`
2. **Stockage** : Sauvegarder le token en base de données
3. **Comparaison** : `POST /face/match`, avec la limite ci-dessus

---

### 📖 Documentation

- [Guide API complet](https://github.com/Jorgo69/vision-afrique-ethique-python3/blob/dev/docs/api/API.md)
- [Code source](https://github.com/Jorgo69/vision-afrique-ethique-python3)

---

### 🔒 Sécurité

⚠️ **Important avant déploiement :**
- Changez les secrets dans `.env`
- Utilisez HTTPS en production
- Lancez uvicorn avec `--no-proxy-headers`, sinon la limite de débit peut être contournée
- Ne loggez JAMAIS les images

---

### 📞 Support

- **GitHub Issues** : [Signaler un bug](https://github.com/Jorgo69/vision-afrique-ethique-python3/issues)
"""
