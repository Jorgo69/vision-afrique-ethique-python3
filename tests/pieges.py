"""
Fabrique des fichiers piégés pour les tests.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 21:36
@ Description: Images géantes, JPEG à passes répétées, PNG en miettes, photo avec GPS
"""
import io
import re
import struct
import zlib

from PIL import Image

SCRIPT = b"<script>alert('cache')</script>"


def _bloc(nom: bytes, contenu: bytes) -> bytes:
    """Écrit un bloc PNG avec sa somme de contrôle."""
    return struct.pack(">I", len(contenu)) + nom + contenu + struct.pack(">I", zlib.crc32(nom + contenu))


def png(largeur: int, hauteur: int, avant_pixels: bytes = b"") -> bytes:
    """Fabrique un PNG gris uni, minuscule même quand ses dimensions sont énormes."""
    entete = struct.pack(">IIBBBBB", largeur, hauteur, 8, 0, 0, 0, 0)
    # Les lignes sont compressées une par une pour ne jamais tenir l'image entière en mémoire
    compresseur = zlib.compressobj()
    ligne = b"\0" * (largeur + 1)
    pixels = b"".join(compresseur.compress(ligne) for _ in range(hauteur)) + compresseur.flush()
    return (
        b"\x89PNG\r\n\x1a\n" + _bloc(b"IHDR", entete) + avant_pixels + _bloc(b"IDAT", pixels) + _bloc(b"IEND", b"")
    )


def png_deux_entetes() -> bytes:
    """PNG géant qui annonce ensuite de petites dimensions, pour tromper un seul des deux lecteurs."""
    return png(20_000, 20_000, _bloc(b"IHDR", struct.pack(">IIBBBBB", 300, 300, 8, 0, 0, 0, 0)))


def png_en_miettes(blocs: int) -> bytes:
    """PNG valide rempli de blocs vides, long à parcourir."""
    return png(300, 300, _bloc(b"abCd", b"") * blocs)


def jpeg(largeur: int = 300, hauteur: int = 300, **options: object) -> bytes:
    """Fabrique un JPEG uni."""
    sortie = io.BytesIO()
    Image.new("L", (largeur, hauteur), 90).save(sortie, "JPEG", **options)
    return sortie.getvalue()


def jpeg_en_miettes(segments: int) -> bytes:
    """JPEG valide rempli de commentaires vides."""
    base = jpeg()
    return base[:2] + b"\xff\xfe\x00\x02" * segments + base[2:]


def jpeg_a_passes(passes: int, cote: int = 300) -> bytes:
    """JPEG progressif dont la dernière passe est répétée : chacune oblige à reparcourir l'image."""
    base = jpeg(cote, cote, progressive=True)
    derniere = [trouve.start() for trouve in re.finditer(rb"\xff\xda", base)][-1]
    return base[:-2] + base[derniere:-2] * passes + b"\xff\xd9"


def avec_commentaire(contenu: bytes, commentaire: bytes) -> bytes:
    """Ajoute un commentaire au début d'un JPEG."""
    return contenu[:2] + b"\xff\xfe" + struct.pack(">H", len(commentaire) + 2) + commentaire + contenu[2:]


def image(format_reel: str, mode: str = "RGB", taille: tuple[int, int] = (300, 300)) -> bytes:
    """Fabrique une image unie dans le format demandé."""
    sortie = io.BytesIO()
    Image.new(mode, taille).save(sortie, format_reel)
    return sortie.getvalue()


def photo_bavarde() -> bytes:
    """Photo couchée avec appareil, position GPS, commentaire, profil et script ajouté à la fin."""
    photo = Image.new("RGB", (400, 300), "white")
    # Un coin rouge permet de vérifier que l'image est remise dans le bon sens
    photo.paste("red", (0, 0, 100, 100))
    exif = Image.Exif()
    exif[0x0112] = 6
    exif[0x010F] = "MARQUE-SECRETE"
    exif.get_ifd(0x8825).update({1: "N", 2: (6.0, 21.0, 0.0), 3: "E", 4: (2.0, 26.0, 0.0)})
    sortie = io.BytesIO()
    photo.save(sortie, "JPEG", exif=exif, comment=b"COMMENTAIRE-SECRET", icc_profile=b"PROFIL-SECRET", quality=95)
    return sortie.getvalue() + SCRIPT
