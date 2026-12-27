"""
Hachage des empreintes de visage et vérification des tokens (voir E-001 pour la limite connue).

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 23:11

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 08:58
"""
# Import des bibliothèques de sécurité et de configuration

# hashlib pour les fonctions de hachage standard (comme SHA-256)
import hashlib

# re pour contrôler la forme des tokens reçus
import re

# os pour les opérations basiques (non strictement nécessaire ici mais bonne pratique)
# typing pour les annotations de type
# numpy pour manipuler l'embedding (vecteur de floats)
import numpy as np

# argon2 pour le hachage coûteux en ressources (résistant à la force brute)
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, VerifyMismatchError
from argon2.low_level import ARGON2_VERSION, Type, hash_secret  # ✅ AJOUTÉ

# Importation des paramètres de sécurité depuis la configuration centrale
from core.config import settings
from core.logger import setup_logger

logger = setup_logger(__name__)

# Réglages Argon2, communs à la création et à la vérification des tokens
TEMPS = 2         # Nombre d'itérations
MEMOIRE = 65536   # Mémoire utilisée, en Kio
PARALLELISME = 4  # Nombre de fils

# Forme exacte de nos tokens : nos réglages, un sel de 16 octets, un condensé de 32 octets.
# Argon2 lit ses réglages dans le token : sans ce contrôle, l'appelant choisirait le coût (E-009).
_NOTRE_TOKEN = re.compile(
    rf"\$argon2id\$v={ARGON2_VERSION}\$m={MEMOIRE},t={TEMPS},p={PARALLELISME}"
    r"\$[A-Za-z0-9+/]{22}\$[A-Za-z0-9+/]{43}"
)

# Initialisation de l'instance Argon2
# C'est l'équivalent de définir les coûts (mémoire, temps, parallélisme) pour le hachage.
# Ces paramètres peuvent être ajustés en fonction de la performance requise.
ph = PasswordHasher(
    time_cost=TEMPS,
    memory_cost=MEMOIRE,
    parallelism=PARALLELISME
)

# --- FONCTION CLÉ : DOUBLE HACHAGE ---

def hash_embedding(embedding: list[float]) -> str:
    """
    Applique un double hachage irréversible et salé à l'embedding biométrique.

    Étape 1: Hachage rapide (SHA-256) du vecteur pour le convertir en une chaîne
             de bytes unique et reproductible.
    Étape 2: Hachage lent (Argon2) du résultat en utilisant les secrets du projet
             comme "sel" renforcé.

    Input: Liste de floats (l'empreinte du visage).
    Output: Chaîne de caractères représentant le token cryptographique (irréversible).
    """

    # --- 1. Préparation de la donnée brute (Hash initial reproductible) ---

    # 1.1 Convertir l'embedding List[float] en array numpy (nécessaire pour tobytes())
    embedding_array = np.array(embedding, dtype=np.float32)

    # 1.2 Sérialiser l'array numpy en bytes
    # Les embeddings doivent TOUJOURS être sérialisés de manière standard (ex: little-endian)
    embedding_bytes = embedding_array.tobytes(order='C')

    # 1.3 Hashage rapide (SHA-256)
    # On applique un premier hash simple sur les bytes de l'embedding.
    # Ceci garantit que même une micro-variation dans l'embedding donne un input Argone2 complètement différent.
    sha256_hash = hashlib.sha256(embedding_bytes).hexdigest()

    # --- 2. Renforcement du Hachage (Argon2) avec les Secrets (Double Hashage) ---

    # 2.1 Concaténation du hash SHA-256 avec le premier secret
    # C'est une méthode de "salage" simple mais efficace pour les tokens biométriques.
    # Le SECRET_PART1 est utilisé comme "mot de passe" pour Argon2 (Argon2 est conçu pour les mots de passe)
    input_for_argon = sha256_hash + settings.VISION_SECRET_PART1

    # 2.2 Hachage Argon2 (le hachage lent et sécurisé)
    # Le SECRET_PART2 est utilisé comme un sel statique supplémentaire pour renforcer.
    # WARNING: Le sel pour Argon2 devrait idéalement être unique par utilisateur.
    # Ici, nous utilisons SECRET_PART2 pour une "clé statique forte".
    try:
        # encode(encoding='utf-8') convertit la chaîne en bytes, obligatoire pour Argon2
        # Le 'salt' ici est le secret statique, le 'password' est la concaténation SHA + Secret1
        token_argon2 = hash_secret(
            secret=input_for_argon.encode('utf-8'),
            salt=settings.VISION_SECRET_PART2.encode('utf-8')[:16],  # Argon2 nécessite exactement 16 bytes
            time_cost=TEMPS,
            memory_cost=MEMOIRE,
            parallelism=PARALLELISME,
            hash_len=32,
            type=Type.ID  # Argon2id
        )

        # Le résultat est une chaîne de caractères formatée ($argon2id$...)
        # hash_secret renvoie des bytes ASCII : on les décode pour tenir le type annoncé
        return token_argon2.decode("ascii")

    except Exception as e:
        # Gestion des erreurs (ex: secrets trop courts, problème de mémoire, etc.)
        logger.error("Hachage Argon2 impossible", exc_info=True)
        raise RuntimeError("Échec de la génération du token sécurisé.") from e

# --- FONCTION DE VÉRIFICATION (POUR PHASE 3) ---

# Cette fonction ne sera utilisée qu'en Phase 3 (Job Match)
def verify_token(embedding: list[float], hashed_token: str) -> bool:
    """
    Vérifie si un embedding brut correspond à un token Argon2 haché.
    (NON REQUIS POUR LA PHASE 2, MAIS PRÊT POUR LA PHASE 3)

    Un token qui n'a pas exactement la forme des nôtres est refusé sans calcul (E-009).
    """
    # 0. Refuser avant de calculer : les réglages écrits dans le token fixent le coût
    if not _NOTRE_TOKEN.fullmatch(hashed_token):
        return False

    # 1. Régénérer l'input SHA-256 du nouvel embedding
    embedding_array = np.array(embedding, dtype=np.float32)
    embedding_bytes = embedding_array.tobytes(order='C')
    sha256_hash = hashlib.sha256(embedding_bytes).hexdigest()

    # 2. Régénérer l'input Argon2
    input_for_argon = sha256_hash + settings.VISION_SECRET_PART1

    # 3. Vérification Argon2 (utilise la configuration de hachage par défaut)
    try:
        # Cette méthode prend l'input brut et le compare au hash stocké.
        # Elle inclut la logique pour extraire le sel (SECRET_PART2) du hash stocké.
        ph.verify(
            hashed_token,
            input_for_argon.encode('utf-8')
        )
        return True
    except VerifyMismatchError:
        # Le hachage ne correspond pas
        return False
    except (VerificationError, ValueError):
        # Token illisible par Argon2. Toute autre panne remonte : la masquer ferait croire à un autre visage
        logger.warning("Vérification Argon2 impossible", exc_info=True)
        return False
