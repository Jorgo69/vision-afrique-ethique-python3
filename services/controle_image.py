"""
Contrôle une image sans l'ouvrir (E-011, E-014).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 21:37
@ Description: Vrai format, dimensions, nombre de passes et de blocs, lus sans décoder les pixels

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 09:58
"""
import io
import re

from PIL import Image

from core.errors import ErrorCode

FORMATS = ("JPEG", "PNG", "WEBP")
# 50 mégapixels, soit les plus grandes photos de téléphone courantes : environ 350 Mo une fois ouvertes
PIXELS_MAX = 50_000_000
# Un JPEG progressif normal compte une dizaine de passes, et chacune fait reparcourir toute l'image
PASSES_MAX = 30
# Une photo normale a quelques dizaines de blocs avant ses pixels
BLOCS_MAX = 1_000

_SIGNATURE_JPEG = b"\xff\xd8"
_SIGNATURE_PNG = b"\x89PNG\r\n\x1a\n"
# Débuts des formats courants que l'API n'accepte pas, pour répondre « mauvais format » et non « illisible »
_AUTRES_FORMATS = re.compile(rb"GIF8|BM|II\*\0|MM\0\*|%PDF|.{4}ftyp", re.DOTALL)

# Repère JPEG : FF suivi d'un code. FF00 est un octet de pixels, FFD0 à FFD7 des points de reprise.
_REPERE_JPEG = re.compile(rb"\xff([^\x00\xd0-\xd7\xff])", re.DOTALL)
_FIN_JPEG, _PASSE_JPEG, _SANS_LONGUEUR = 0xD9, 0xDA, (0x01, 0xD8)


class ImageRefusee(ValueError):
    """Image refusée par le contrôle, avec le code d'erreur à renvoyer."""

    def __init__(self, code: ErrorCode, photo: int | None = None) -> None:
        """
        @param code - raison du refus
        @param photo - numéro de la photo, à partir de 1, quand il y en a plusieurs
        """
        super().__init__(code.value)
        self.code = code
        self.photo = photo


def controler_image(contenu: bytes) -> None:
    """
    Vérifie qu'une image peut être ouverte sans danger. Le nom et le type annoncés sont ignorés.

    @param contenu - fichier reçu
    @throws ImageRefusee si le fichier est piégé, trop grand, illisible ou d'un autre format
    """
    if _AUTRES_FORMATS.match(contenu):
        raise ImageRefusee(ErrorCode.INVALID_IMAGE_FORMAT)

    # Avant Pillow : parcourir des centaines de milliers de blocs lui prend plusieurs secondes
    if _trop_decoupee(contenu):
        raise ImageRefusee(ErrorCode.IMAGE_CORRUPTED)

    try:
        # Image.open lit seulement l'en-tête, et uniquement avec les trois lecteurs utiles
        with Image.open(io.BytesIO(contenu), formats=FORMATS) as image:
            largeur, hauteur = image.size
    except Image.DecompressionBombError as e:
        raise ImageRefusee(ErrorCode.IMAGE_DIMENSIONS_TOO_LARGE) from e
    except (OSError, ValueError, SyntaxError) as e:
        raise ImageRefusee(ErrorCode.IMAGE_CORRUPTED) from e

    if largeur * hauteur > PIXELS_MAX:
        raise ImageRefusee(ErrorCode.IMAGE_DIMENSIONS_TOO_LARGE)


def _trop_decoupee(contenu: bytes) -> bool:
    """Indique si l'image contient trop de blocs ou de passes pour être honnête."""
    if contenu.startswith(_SIGNATURE_JPEG):
        return _jpeg_trop_decoupe(contenu)
    if contenu.startswith(_SIGNATURE_PNG):
        return _png_trop_decoupe(contenu)
    return False


def _jpeg_trop_decoupe(contenu: bytes) -> bool:
    """Compte les blocs et les passes d'un JPEG, jusqu'à la fin de l'image."""
    position, blocs, passes = len(_SIGNATURE_JPEG), 0, 0
    while repere := _REPERE_JPEG.search(contenu, position):
        code, position = repere[1][0], repere.end()
        if code == _FIN_JPEG:
            return False
        blocs += 1
        passes += code == _PASSE_JPEG
        if blocs > BLOCS_MAX or passes > PASSES_MAX:
            return True
        # Sauter le contenu du bloc : une miniature cachée dedans a ses propres repères
        if code not in _SANS_LONGUEUR:
            position += int.from_bytes(contenu[position : position + 2])
    return False


def _png_trop_decoupe(contenu: bytes) -> bool:
    """Compte les blocs d'un PNG placés avant ses pixels."""
    position = len(_SIGNATURE_PNG)
    for _ in range(BLOCS_MAX):
        longueur, nom = int.from_bytes(contenu[position : position + 4]), contenu[position + 4 : position + 8]
        if nom in (b"IDAT", b""):
            return False
        # Chaque bloc ajoute sa longueur, son nom et sa somme de contrôle : 12 octets
        position += longueur + 12
    return True
