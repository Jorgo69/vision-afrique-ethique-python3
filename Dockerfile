# ============================================
# ÉTAPE 1 : Image de base
# ============================================
# On part de l'image officielle Python 3.12, la version minimale du code (E-013)
# "slim" = version légère sans les outils inutiles (gagne de la place)
FROM python:3.12-slim

# ============================================
# ÉTAPE 2 : Configuration du conteneur
# ============================================
# Définit le dossier de travail (comme faire cd /app)
WORKDIR /app

# ============================================
# ÉTAPE 3 : Installer les dépendances système
# ============================================
# libgl1, libglib2.0-0 = demandées par OpenCV
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# ============================================
# ÉTAPE 4 : Copier les requirements
# ============================================
# On copie juste requirements.txt d'abord
# (stratégie pour cache Docker : moins de rebuild)
COPY requirements.txt .

# ============================================
# ÉTAPE 5 : Installer les dépendances Python
# ============================================
# --no-cache-dir = économise de l'espace
RUN pip install --no-cache-dir -r requirements.txt

# ============================================
# ÉTAPE 6 : Télécharger et vérifier les modèles de visage
# ============================================
# Inclus dans l'image : l'API n'a pas besoin d'internet. Avant le code, pour ne pas recommencer à chaque changement
COPY services/modeles.py services/modeles.py
RUN python -m services.modeles

# ============================================
# ÉTAPE 7 : Copier tout le code
# ============================================
COPY . .

# Base des cahiers : à garder hors du conteneur, sinon elle disparaît avec lui
# docker run -v cahiers:/app/donnees ...
VOLUME /app/donnees

# ============================================
# ÉTAPE 8 : Exposer le port
# ============================================
# Expose le port 8000 (permet à Render de rediriger le trafic)
EXPOSE 8000

# ============================================
# ÉTAPE 9 : Commande de démarrage
# ============================================
# Lance uvicorn sur 0.0.0.0:8000
# 0.0.0.0 = écoute sur TOUTES les interfaces réseau (important pour Render)
# --host 0.0.0.0 = accessible depuis l'extérieur
# --no-proxy-headers = ne pas croire l'adresse écrite dans X-Forwarded-For (elle s'invente)
# --no-access-log = nos journaux le remplacent, sans l'adresse réseau des utilisateurs
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers", "--no-access-log"]