"""
Programme à part : change un PDF, HEIC, AVIF, TIFF ou BMP en images JPEG.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 17:27
@ Description: Lancé par conversion.py. N'importe rien de l'API : un fichier piégé n'y trouve aucun secret (D-067)
"""
import io
import resource
import struct
import sys

import pi_heif
import pypdfium2
from PIL import Image, ImageOps

# Recto et verso
PAGES_MAX = 2
# Une feuille A4 à 300 points par pouce : une carte y garde environ 1 000 points de large
COTE_PAGE = 3_509
# Une page de la taille d'une carte ne gagne rien à être agrandie davantage
AGRANDISSEMENT_MAX = 600 / 72
PIXELS_MAX = 50_000_000
MEMOIRE_MAX = 1_500 * 1024**2
SECONDES_MAX = 20
FORMATS = ("HEIF", "AVIF", "TIFF", "BMP")

# Codes de sortie, traduits par conversion.py
PDF_REFUSE, TROP_GRANDE, ILLISIBLE = 3, 4, 5


def pages_pdf(contenu: bytes) -> list[Image.Image]:
    """
    Dessine les pages d'un PDF. Ni script, ni lien, ni pièce jointe n'est ouvert.

    @throws SystemExit s'il est protégé, abîmé, vide ou trop long
    """
    try:
        document = pypdfium2.PdfDocument(contenu)
        if not 1 <= len(document) <= PAGES_MAX:
            sys.exit(PDF_REFUSE)
        images = []
        for page in document:
            cote = max(page.get_size())
            if not cote > 0:
                sys.exit(PDF_REFUSE)
            images.append(page.render(scale=min(COTE_PAGE / cote, AGRANDISSEMENT_MAX)).to_pil())
    except pypdfium2.PdfiumError:
        sys.exit(PDF_REFUSE)
    return images


def image_seule(contenu: bytes) -> Image.Image:
    """
    @returns la première image du fichier, dans le bon sens
    @throws SystemExit si elle est trop grande
    """
    pi_heif.register_heif_opener()
    image = Image.open(io.BytesIO(contenu), formats=FORMATS)
    if image.width * image.height > PIXELS_MAX:
        sys.exit(TROP_GRANDE)
    return ImageOps.exif_transpose(image)


def main() -> None:
    """Lit un fichier sur l'entrée, écrit chaque image précédée de sa longueur."""
    # Un fichier piégé s'arrête ici, et non en prenant toute la mémoire du serveur
    resource.setrlimit(resource.RLIMIT_AS, (MEMOIRE_MAX, MEMOIRE_MAX))
    resource.setrlimit(resource.RLIMIT_CPU, (SECONDES_MAX, SECONDES_MAX))
    contenu = sys.stdin.buffer.read()
    try:
        images = pages_pdf(contenu) if contenu.startswith(b"%PDF") else [image_seule(contenu)]
        for image in images:
            sortie = io.BytesIO()
            image.convert("RGB").save(sortie, "JPEG", quality=95)
            sys.stdout.buffer.write(struct.pack(">I", sortie.tell()) + sortie.getvalue())
    except Image.DecompressionBombError:
        sys.exit(TROP_GRANDE)
    except Exception:  # noqa: BLE001 - quelle que soit la panne, le fichier n'est pas lisible
        sys.exit(ILLISIBLE)


if __name__ == "__main__":
    main()
