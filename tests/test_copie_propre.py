"""
Copie propre d'une photo : seuls les pixels visibles restent.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 21:38
@ Description: Métadonnées supprimées, sens corrigé, réduction réglable, octets quelconques
"""
import io

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from PIL import Image

from services.controle_image import ImageRefusee, controler_image
from services.copie_propre import Reduction, copier_proprement
from tests import pieges

SECRETS = [b"MARQUE-SECRETE", b"COMMENTAIRE-SECRET", b"PROFIL-SECRET", pieges.SCRIPT, b"Exif", b"GPS"]


def ouvrir(contenu: bytes) -> Image.Image:
    """Ouvre une image et charge ses pixels."""
    image = Image.open(io.BytesIO(contenu))
    image.load()
    return image


@pytest.mark.parametrize("reduction", [None, Reduction()], ids=["sans-perte", "reduite"])
def test_rien_de_cache_ne_reste(reduction):
    """GPS, appareil, commentaire, profil et script ajouté disparaissent."""
    bavarde = pieges.photo_bavarde()
    # Vérifier que la photo de départ contient bien ce qu'on prétend enlever
    assert all(secret in bavarde for secret in SECRETS[:5]) and ouvrir(bavarde).getexif().get_ifd(0x8825)

    propre = copier_proprement(bavarde, reduction)
    assert not [secret for secret in SECRETS if secret in propre]
    image = ouvrir(propre)
    assert not image.getexif() and not {"exif", "icc_profile", "comment", "xmp"} & image.info.keys()


def test_photo_remise_dans_le_bon_sens():
    """La photo couchée est redressée : le coin rouge passe de gauche à droite."""
    image = ouvrir(copier_proprement(pieges.photo_bavarde()))
    assert image.size == (300, 400)
    rouge, blanc = image.getpixel((280, 20)), image.getpixel((20, 20))
    assert rouge[1] < 50 and blanc[1] > 200


def test_copie_sans_perte_garde_les_memes_pixels(sample_image_bytes):
    """Sans réduction, aucun pixel ne change."""
    copie = ouvrir(copier_proprement(sample_image_bytes))
    assert np.array_equal(np.asarray(copie), np.asarray(ouvrir(sample_image_bytes).convert("RGB")))


def test_partie_transparente_ne_cache_rien():
    """Un pixel transparent devient blanc au lieu de révéler la couleur cachée dessous."""
    sortie = io.BytesIO()
    Image.new("RGBA", (300, 300), (255, 0, 0, 0)).save(sortie, "PNG")
    assert ouvrir(copier_proprement(sortie.getvalue())).getpixel((0, 0)) == (255, 255, 255)


def test_gris_16_bits_garde_sa_luminosite():
    """Un gris moyen sur 16 bits reste un gris moyen."""
    sortie = io.BytesIO()
    Image.fromarray(np.full((300, 300), 32768, np.uint16)).save(sortie, "PNG")
    assert ouvrir(copier_proprement(sortie.getvalue())).getpixel((0, 0)) == (128, 128, 128)


def test_reduction_plus_legere_et_reglable(sample_image_bytes):
    """La réduction allège la photo, garde ses dimensions par défaut et respecte le côté maximal demandé."""
    reduite = copier_proprement(sample_image_bytes, Reduction())
    assert len(reduite) < len(sample_image_bytes)
    assert ouvrir(reduite).format == "WEBP"
    assert ouvrir(reduite).size == ouvrir(sample_image_bytes).size
    petite = copier_proprement(sample_image_bytes, Reduction(cote_max=306))
    assert ouvrir(petite).size == (204, 306)
    assert len(copier_proprement(sample_image_bytes, Reduction(qualite=20))) < len(reduite)


def test_image_plus_longue_que_la_limite_webp():
    """Une image de 20 000 pixels de long est ramenée au maximum du WebP au lieu d'échouer."""
    assert max(ouvrir(copier_proprement(pieges.png(20_000, 300), Reduction())).size) == 16_383


@pytest.mark.parametrize("valeurs", [{"qualite": 0}, {"qualite": 101}, {"cote_max": 0}, {"cote_max": 16_384}])
def test_reglage_impossible_refuse(valeurs):
    """Un réglage hors limites est refusé tout de suite."""
    with pytest.raises(ValueError, match="entre"):
        Reduction(**valeurs)


@pytest.mark.parametrize(
    "contenu",
    [pieges.photo_bavarde()[:2000], pieges.png(300, 300)[:60], pieges.png(20_000, 20_000), pieges.jpeg_a_passes(500)],
    ids=["jpeg-coupe", "png-coupe", "geante", "passes"],
)
def test_image_inutilisable_refusee(contenu):
    """La copie contrôle l'image elle-même, et refuse aussi celles coupées en route."""
    with pytest.raises(ImageRefusee):
        copier_proprement(contenu)


@settings(max_examples=300, deadline=None)
@given(
    debut=st.sampled_from([b"", b"\xff\xd8", b"\x89PNG\r\n\x1a\n", b"RIFF\x40\0\0\0WEBPVP8 ", pieges.jpeg(), pieges.png(300, 300)]),
    place=st.integers(0, 2000),
    suite=st.binary(max_size=200),
)
def test_octets_quelconques(debut, place, suite):
    """Quels que soient les octets, le contrôle accepte ou refuse proprement, sans autre erreur."""
    contenu = debut[:place] + suite + debut[place + len(suite) :]
    try:
        controler_image(contenu)
        copier_proprement(contenu)
    except ImageRefusee:
        pass
