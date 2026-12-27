"""
Fabrique une copie propre d'une photo, réduite si on le demande.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 21:38
@ Description: Ne garde que les pixels visibles : ni GPS, ni métadonnées, ni contenu caché

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:52
"""
import io
import struct
from dataclasses import dataclass

from PIL import Image, ImageOps

from core.errors import ErrorCode
from services.controle_image import FORMATS, ImageRefusee, controler_image

# Le format WebP ne permet pas de côté plus long
COTE_MAX_WEBP = 16_383


@dataclass(frozen=True)
class Reduction:
    """Réglages de la photo gardée. Départ prudent, à ajuster sur de vraies photos (T-02)."""

    qualite: int = 50
    cote_max: int = COTE_MAX_WEBP

    def __post_init__(self) -> None:
        """@throws ValueError si un réglage est hors limites"""
        if not 1 <= self.qualite <= 100:
            raise ValueError("La qualité doit être entre 1 et 100")
        if not 1 <= self.cote_max <= COTE_MAX_WEBP:
            raise ValueError(f"Le côté maximal doit être entre 1 et {COTE_MAX_WEBP}")


def ouvrir_proprement(contenu: bytes) -> Image.Image:
    """
    Ouvre une photo sans rien garder d'autre que ses pixels visibles, dans le bon sens.

    @param contenu - fichier reçu, contrôlé ici avant ouverture
    @returns une image RGB sans aucune information attachée
    @throws ImageRefusee si l'image est piégée, coupée ou illisible
    """
    controler_image(contenu)
    try:
        with Image.open(io.BytesIO(contenu), formats=FORMATS) as image:
            return _pixels_visibles(image)
    except (OSError, ValueError, SyntaxError, EOFError, struct.error) as e:
        raise ImageRefusee(ErrorCode.IMAGE_CORRUPTED) from e


def copier_proprement(contenu: bytes, reduction: Reduction | None = None) -> bytes:
    """
    Réécrit une photo à partir de ses seuls pixels visibles, dans le bon sens.

    @param contenu - fichier reçu, contrôlé ici avant ouverture
    @param reduction - sans elle, PNG aux pixels identiques, pour l'OCR ; avec elle, WebP léger, à garder
    @returns une image sans EXIF, GPS, commentaire, profil ni octets ajoutés
    @throws ImageRefusee si l'image est piégée, coupée ou illisible
    """
    propre = ouvrir_proprement(contenu)
    sortie = io.BytesIO()
    if reduction is None:
        # Compression rapide : cette copie sert à la lecture, puis disparaît
        propre.save(sortie, "PNG", compress_level=1)
    else:
        # thumbnail garde les proportions et n'agrandit jamais
        propre.thumbnail((reduction.cote_max, reduction.cote_max))
        propre.save(sortie, "WEBP", quality=reduction.qualite)
    return sortie.getvalue()


def _pixels_visibles(image: Image.Image) -> Image.Image:
    """
    Redresse l'image et la convertit en couleurs simples, sans rien d'autre.

    @param image - image ouverte, pas encore décodée
    @returns une image RGB sans aucune information attachée
    """
    droite = ImageOps.exif_transpose(image)

    if droite.mode.startswith("I"):
        # 16 bits : ramener à 8, sinon la conversion transforme presque tout en blanc
        droite = droite.convert("I").point(lambda valeur: valeur * (1 / 256)).convert("L")

    if droite.has_transparency_data:
        # Poser sur du blanc : une couleur cachée sous la transparence ne doit pas réapparaître
        fond = Image.new("RGBA", droite.size, "white")
        droite = Image.alpha_composite(fond, droite.convert("RGBA"))

    propre = droite.convert("RGB")
    # Pillow réécrit dans le fichier ce qui reste ici, dont le profil de couleur
    propre.info.clear()
    return propre
