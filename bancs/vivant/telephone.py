"""
Ouvre la page de capture à un téléphone du même Wi-Fi, et à lui seul (T-21).

Le navigateur d'un téléphone refuse la caméra sans HTTPS : un certificat est créé à chaque lancement.
La page n'a pas de clé : un code secret, porté par le code QR, la ferme aux autres appareils du Wi-Fi.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 18:01
@ Description: Adresse du PC, certificat, code QR et porte fermée par un code
"""
import datetime as dt
import ipaddress
import secrets
import socket
from http.cookies import CookieError, SimpleCookie
from pathlib import Path
from urllib.parse import parse_qs

import cv2
import numpy as np
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

COOKIE = "essai"
# Un certificat neuf à chaque lancement : inutile de le faire durer
DUREE = dt.timedelta(days=2)
# Bord blanc demandé par la norme des codes QR, en carrés
BORD = 4


def adresse_locale() -> str:
    """
    Trouve l'adresse de ce PC sur le Wi-Fi.

    @throws OSError si le PC n'est relié à aucun réseau
    """
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as prise:
        # En UDP, « connecter » choisit la carte réseau sans rien envoyer
        prise.connect(("192.0.2.1", 9))
        return str(prise.getsockname()[0])


def creer_certificat(adresse: str, dossier: Path) -> tuple[Path, Path]:
    """
    Crée un certificat pour cette seule adresse.

    @returns le fichier du certificat, puis celui de sa clé, lisible par l'utilisateur seul
    """
    cle = ec.generate_private_key(ec.SECP256R1())
    nom = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, adresse)])
    maintenant = dt.datetime.now(dt.UTC)
    certificat = (
        x509.CertificateBuilder()
        .subject_name(nom)
        .issuer_name(nom)
        .public_key(cle.public_key())
        .serial_number(x509.random_serial_number())
        # Une heure de marge : l'horloge du téléphone peut retarder
        .not_valid_before(maintenant - dt.timedelta(hours=1))
        .not_valid_after(maintenant + DUREE)
        .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(adresse))]), critical=False)
        .sign(cle, hashes.SHA256())
    )
    fichier, fichier_cle = dossier / "certificat.pem", dossier / "cle.pem"
    fichier.write_bytes(certificat.public_bytes(serialization.Encoding.PEM))
    fichier_cle.touch(mode=0o600)
    fichier_cle.write_bytes(
        cle.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
        )
    )
    return fichier, fichier_cle


def dessiner_qr(texte: str) -> str:
    """@returns le code QR à afficher dans un terminal, noir sur blanc quel que soit son thème"""
    # OpenCV ajoute déjà un bord, trop mince : le retirer avant de mettre le bon
    image = cv2.QRCodeEncoder.create().encode(texte)
    noirs = np.argwhere(image < 128)
    haut, gauche = noirs.min(axis=0)
    bas, droite = noirs.max(axis=0)
    carres = np.pad(image[haut : bas + 1, gauche : droite + 1] < 128, BORD)
    if len(carres) % 2:
        carres = np.pad(carres, ((0, 1), (0, 0)))
    # Un caractère porte deux carrés, l'un sur l'autre : le dessin reste carré
    signes = {(False, False): " ", (True, False): "▀", (False, True): "▄", (True, True): "█"}
    lignes = (
        "".join(signes[bool(dessus), bool(dessous)] for dessus, dessous in zip(carres[i], carres[i + 1], strict=True))
        for i in range(0, len(carres), 2)
    )
    return "\n".join(f"\033[30;107m{ligne}\033[0m" for ligne in lignes)


class Porte:
    """
    Ne laisse entrer que l'appareil qui a ouvert le lien avec le code.

    Le lien dépose un cookie, que le navigateur renvoie ensuite seul à chaque demande.
    """

    def __init__(self, app: ASGIApp, code: str) -> None:
        """@param code - secret du lien, neuf à chaque lancement"""
        self.app = app
        self.code = code.encode()

    def _juste(self, valeur: str) -> bool:
        """Compare en temps constant : la durée de la réponse ne dit rien du code."""
        return secrets.compare_digest(valeur.encode(), self.code)

    def _a_le_cookie(self, scope: Scope) -> bool:
        """@returns vrai si la demande porte le cookie déposé par le lien"""
        for nom, valeur in scope["headers"]:
            if nom == b"cookie":
                try:
                    cookie = SimpleCookie(valeur.decode("latin-1")).get(COOKIE)
                except CookieError:
                    return False
                if cookie is not None and self._juste(cookie.value):
                    return True
        return False

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Refuse tout ce qui n'a ni le cookie, ni le code dans le lien."""
        if scope["type"] == "lifespan":
            await self.app(scope, receive, send)
            return
        if scope["type"] != "http":
            # Aucune autre sorte de connexion n'est servie ici
            return
        if self._a_le_cookie(scope):
            await self.app(scope, receive, send)
            return
        codes = parse_qs(scope["query_string"].decode("latin-1")).get("code", [""])
        if scope["path"] != "/" or not self._juste(codes[0]):
            await PlainTextResponse("Ouvrez cette page avec le code QR affiché sur le PC.", 403)(scope, receive, send)
            return

        async def deposer(message: Message) -> None:
            """Ajoute le cookie à la première réponse."""
            if message["type"] == "http.response.start":
                cookie = f"{COOKIE}={self.code.decode()}; Path=/; HttpOnly; Secure; SameSite=Strict"
                message["headers"] = [*message["headers"], (b"set-cookie", cookie.encode())]
            await send(message)

        await self.app(scope, receive, deposer)
