"""
Tokens de visage : l'empreinte est chiffrée, puis comparée par ressemblance (D-049).

Un token s'écrit « version.modèle.repère de clé.contenu chiffré ». Le contenu ne peut être ni lu
ni modifié sans la clé du serveur, et rien n'est stocké ici.

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 23:11

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 09:28

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 21:34
"""
import hashlib
import re
import secrets
from base64 import urlsafe_b64decode, urlsafe_b64encode

import numpy as np
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from numpy.typing import NDArray

from core.config import settings

VERSION = "v1"
# Les empreintes de deux modèles ne se comparent pas : en changer oblige à recréer les tokens
MODELE = "sface-2021dec"
# Nombres sur 2 octets, dans un ordre fixe : token deux fois plus court, sans effet sur la ressemblance
_TYPE = "<f2"
_DIMENSIONS = 128
# Nombre au hasard exigé par AES-GCM, différent pour chaque token
_NONCE = 12
# 12 octets de hasard, 256 d'empreinte et 16 de contrôle donnent 379 caractères
_FORME = re.compile(r"([a-z0-9]+\.[a-z0-9-]+\.([0-9a-f]{8}))\.([A-Za-z0-9_-]{379})")


class TokenRefuse(ValueError):
    """Token abîmé, modifié, ou créé avec une clé ou un modèle inconnus."""


def _repere(cle: bytes) -> str:
    """@returns de quoi reconnaître une clé dans un token, sans rien révéler d'elle"""
    return hashlib.sha256(b"repere-de-cle" + cle).hexdigest()[:8]


def _entete(cle: bytes) -> str:
    """@returns le début lisible des tokens créés avec cette clé"""
    return f"{VERSION}.{MODELE}.{_repere(cle)}"


def _en_texte(octets: bytes) -> str:
    """@returns des caractères sûrs dans une adresse ou un formulaire"""
    return urlsafe_b64encode(octets).rstrip(b"=").decode()


def chiffrer_empreinte(empreinte: NDArray[np.float32]) -> str:
    """
    Crée un token à partir d'une empreinte. Deux appels ne donnent jamais le même.

    @param empreinte - 128 nombres, de longueur 1
    @returns le token
    """
    cle = settings.cles_visage()[0]
    entete = _entete(cle)
    nonce = secrets.token_bytes(_NONCE)
    # L'en-tête reste lisible, mais le modifier fait échouer le déchiffrement
    chiffre = AESGCM(cle).encrypt(nonce, empreinte.astype(_TYPE).tobytes(), entete.encode())
    return f"{entete}.{_en_texte(nonce + chiffre)}"


def dechiffrer_empreinte(token: str) -> NDArray[np.float32]:
    """
    Retrouve l'empreinte d'un token.

    @param token - valeur reçue, donc quelconque
    @returns 128 nombres
    @throws TokenRefuse si l'API ne l'a pas créé tel quel, sans préciser pourquoi
    """
    # La forme d'abord : un texte énorme ne coûte alors aucun calcul
    parties = _FORME.fullmatch(token)
    if not parties:
        raise TokenRefuse
    entete, repere, texte = parties.groups()
    cle = next((c for c in settings.cles_visage() if _repere(c) == repere), None)
    if cle is None or entete != _entete(cle):
        raise TokenRefuse

    octets = urlsafe_b64decode(texte + "=")
    # Le dernier caractère porte 2 bits inutilisés : n'accepter qu'une seule écriture du token
    if _en_texte(octets) != texte:
        raise TokenRefuse
    try:
        clair = AESGCM(cle).decrypt(octets[:_NONCE], octets[_NONCE:], entete.encode())
    except InvalidTag as e:
        raise TokenRefuse from e
    return np.frombuffer(clair, _TYPE, _DIMENSIONS).astype(np.float32)


def meme_personne(une: NDArray[np.float32], autre: NDArray[np.float32], marge: float = 0.0) -> bool:
    """
    Dit si deux empreintes viennent de la même personne.

    @param une, autre - empreintes de longueur 1 du même modèle
    @param marge - ressemblance en moins acceptée, seulement quand d'autres photos prouvent déjà la personne
    @returns True à partir du seuil mesuré (D-046). La ressemblance exacte ne doit pas sortir d'ici
    """
    return bool(une @ autre >= settings.SEUIL_RESSEMBLANCE - marge)
