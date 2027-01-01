"""
Accepte les formats que l'API ne lit pas elle-même : PDF, HEIC, AVIF, TIFF, BMP.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 17:27
@ Description: Conversion dans un programme à part, limité en temps et en mémoire (D-067)
"""
import re
import struct
import subprocess
import sys
from pathlib import Path

from core.errors import ErrorCode
from core.logger import setup_logger
from services.controle_image import ImageRefusee, controler_image

logger = setup_logger(__name__)

_PROGRAMME = Path(__file__).with_name("conversion_isolee.py")
# Plus que la limite de calcul du programme : il peut attendre son tour sur un serveur chargé
ATTENTE_MAX = 40
# « ftyp » ouvre aussi les vidéos : seules les images sont prises. Les BMP commencent par leur taille, puis quatre zéros
_A_CONVERTIR = re.compile(rb"%PDF-|II\*\0|MM\0\*|BM.{4}\0{4}|.{4}ftyp(?:hei[cxms]|hev[cx]|mif1|msf1|avi[fs])", re.DOTALL)
_REFUS = {3: ErrorCode.PDF_REFUSED, 4: ErrorCode.IMAGE_DIMENSIONS_TOO_LARGE}


def en_images(contenu: bytes) -> list[bytes]:
    """
    Plusieurs secondes de calcul pour un PDF : à lancer hors de la boucle.

    @param contenu - fichier reçu, quelconque. Son nom et le type annoncé sont ignorés
    @returns une image JPEG, PNG ou WebP déjà contrôlée, ou deux pour un PDF de deux pages
    @throws ImageRefusee si le fichier est piégé, illisible, trop grand ou d'un autre format
    """
    if not _A_CONVERTIR.match(contenu):
        controler_image(contenu)
        return [contenu]
    try:
        # Sans variable d'environnement : les clés de l'API n'y entrent pas. -I : ignore les modules du dossier courant
        fini = subprocess.run(  # noqa: S603 (commande fixe)
            [sys.executable, "-I", str(_PROGRAMME)], input=contenu, capture_output=True, timeout=ATTENTE_MAX, env={}, check=False
        )
    except subprocess.TimeoutExpired:
        raise ImageRefusee(ErrorCode.IMAGE_CORRUPTED) from None
    if fini.returncode:
        # Le code seulement : le message pourrait citer le contenu
        logger.warning("Conversion refusée", extra={"champs": {"sortie": fini.returncode}})
        raise ImageRefusee(_REFUS.get(fini.returncode, ErrorCode.IMAGE_CORRUPTED))
    images, reste = [], fini.stdout
    while reste:
        fin = 4 + struct.unpack(">I", reste[:4])[0]
        images.append(reste[4:fin])
        reste = reste[fin:]
    for image in images:
        controler_image(image)
    return images
