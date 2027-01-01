"""
Vrais modèles de visage : détection, qualité, variations d'une photo (T-13 phase 2).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 08:57
@ Description: YuNet et SFace sur la photo de test, seuil 0,40 de D-046

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 21:08
"""
import cv2
import numpy as np
import pytest

from core.errors import ErrorCode
from services.controle_image import ImageRefusee
from services.face_extractor import YuNetSFace, empreinte_du_visage
from services.qualite_visage import NETTETE_MIN, nettete
from tests.conftest import FauxModele

pytestmark = pytest.mark.modele
SEUIL = 0.40


def encoder(image, qualite=95):
    """Transforme une image en fichier JPEG."""
    return cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, qualite])[1].tobytes()


@pytest.fixture
def photo(sample_image_path):
    """Photo de test ouverte."""
    return cv2.imread(sample_image_path)


@pytest.fixture
def reference(sample_image_bytes):
    """Empreinte de la photo d'origine."""
    return empreinte_du_visage(sample_image_bytes)


def refus(contenu):
    """Renvoie le code avec lequel une photo est refusée."""
    with pytest.raises(ImageRefusee) as erreur:
        empreinte_du_visage(contenu)
    return erreur.value.code


def tourner(image, degres):
    """Penche la photo autour de son centre."""
    hauteur, largeur = image.shape[:2]
    matrice = cv2.getRotationMatrix2D((largeur / 2, hauteur / 2), degres, 1)
    return cv2.warpAffine(image, matrice, (largeur, hauteur), borderValue=(200, 200, 200))


@pytest.mark.parametrize(
    "modifier",
    [
        lambda i: i,
        lambda i: np.clip(i * 1.5, 0, 255).astype(np.uint8),
        lambda i: (i * 0.25).astype(np.uint8),
        lambda i: tourner(i, 15),
        lambda i: i[:, ::-1],
        lambda i: cv2.resize(i, None, fx=0.6, fy=0.6, interpolation=cv2.INTER_AREA),
        lambda i: cv2.resize(i, None, fx=8, fy=8, interpolation=cv2.INTER_CUBIC),
        # Personne loin de l'appareil : le visage tient peu de place dans une grande photo
        lambda i: cv2.copyMakeBorder(cv2.resize(i, None, fx=3, fy=3), 900, 900, 1200, 1200, cv2.BORDER_CONSTANT, value=(90, 90, 90)),
    ],
    ids=["recompressee", "claire", "sombre", "penchee", "miroir", "reduite", "agrandie", "lointaine"],
)
def test_meme_photo_modifiee_reconnue(photo, reference, modifier):
    """La même personne garde une empreinte proche malgré les changements courants."""
    assert empreinte_du_visage(encoder(modifier(photo), 80)) @ reference >= SEUIL


@pytest.mark.parametrize("numero", [2, 3])
def test_autre_personne_differente(reference, numero):
    """Une autre personne reste sous le seuil."""
    with open(f"images/image{numero}.jpg", "rb") as fichier:
        assert empreinte_du_visage(fichier.read()) @ reference < SEUIL


def test_recherche_dans_une_copie_reduite():
    """Une photo géante ne ralentit pas la recherche : son plus grand côté est ramené à 640."""
    modele = YuNetSFace()
    tailles = []

    class Espion:
        """Note la taille demandée, puis ne trouve rien."""

        def setInputSize(self, taille):
            """Même nom que dans OpenCV."""
            tailles.append(taille)

        def detect(self, image):
            """Vérifie que l'image a bien la taille annoncée."""
            assert image.shape[1::-1] == tailles[-1]
            return 1, None

    modele._yunet = Espion()
    assert modele.detecter(np.zeros((4000, 1000, 3), np.uint8)) == []
    assert tailles == [(160, 640)]


def test_redresser_ne_modifie_pas_le_visage(photo):
    """Redresser deux fois le même visage donne deux fois la même image."""
    modele = YuNetSFace()
    grande = cv2.resize(photo, None, fx=4, fy=4)
    (visage,) = modele.detecter(grande)
    assert np.array_equal(modele.redresser(grande, visage), modele.redresser(grande, visage))


def test_empreinte_de_longueur_un(reference):
    """128 nombres et une longueur de 1 : un simple produit donne la ressemblance."""
    assert reference.shape == (128,)
    assert np.linalg.norm(reference) == pytest.approx(1, abs=1e-5)


def test_photos_refusees(photo):
    """Chaque photo inutilisable est refusée avec sa vraie raison."""
    assert refus(encoder(np.hstack([photo, photo[:, ::-1]]))) is ErrorCode.MULTIPLE_FACES
    assert refus(encoder(cv2.GaussianBlur(photo, (0, 0), 12))) is ErrorCode.FACE_BLURRY
    assert refus(encoder(np.full((400, 400, 3), 128, np.uint8))) is ErrorCode.NO_FACE_DETECTED
    petite = cv2.resize(photo, None, fx=0.15, fy=0.15, interpolation=cv2.INTER_AREA)
    assert refus(encoder(cv2.copyMakeBorder(petite, 150, 150, 150, 150, cv2.BORDER_CONSTANT))) is ErrorCode.FACE_TOO_SMALL


def test_photo_tournee_par_le_telephone(photo, reference):
    """Une photo prise debout est souvent enregistrée couchée, avec le sens noté à côté."""
    import io

    from PIL import Image

    couchee = Image.fromarray(np.rot90(photo)[:, :, ::-1])
    exif = Image.Exif()
    exif[0x0112] = 6
    sortie = io.BytesIO()
    couchee.save(sortie, "JPEG", exif=exif, quality=95)
    assert empreinte_du_visage(sortie.getvalue()) @ reference >= SEUIL


def test_nettete_ne_depend_pas_de_la_lumiere():
    """Une photo sombre mais nette passe : seul le flou est refusé."""
    damier = cv2.cvtColor(FauxModele.DAMIER, cv2.COLOR_GRAY2BGR)
    sombre = (damier * 0.1).astype(np.uint8)
    assert nettete(sombre) == pytest.approx(nettete(damier), rel=0.1)
    assert nettete(sombre) > NETTETE_MIN
    assert nettete(np.zeros((112, 112, 3), np.uint8)) == 0


@pytest.mark.modele
@pytest.mark.parametrize("cote", [1, -1])
def test_lumiere_de_cote_n_est_pas_du_flou(photo, cote):
    """Une fenêtre sur le côté éclaire la moitié du visage : la photo reste nette (E-024)."""
    from services.face_extractor import reperer_visage

    # Un peu adoucie, comme une caméra de téléphone
    redresse = cv2.GaussianBlur(reperer_visage(encoder(photo)).redresse, (0, 0), 1)
    ombre = 0.05 + 0.95 / (1 + np.exp(-cote * (np.arange(112) - 56) / 3))
    eclairee = (redresse * ombre[None, :, None]).astype(np.uint8)
    assert nettete(eclairee) > NETTETE_MIN
    floue = cv2.GaussianBlur(redresse, (0, 0), 3)
    assert nettete((floue * ombre[None, :, None]).astype(np.uint8)) < NETTETE_MIN


@pytest.mark.parametrize("lumiere", [1, 0.5, 0.25])
def test_flou_refuse_meme_dans_le_noir(photo, lumiere):
    """Dans une photo sombre, l'arrondi des pixels ne doit pas passer pour des détails."""
    floue = cv2.GaussianBlur(photo, (0, 0), 8)
    assert refus(encoder((floue * lumiere).astype(np.uint8))) is ErrorCode.FACE_BLURRY
