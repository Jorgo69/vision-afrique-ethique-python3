"""
Prépare le banc : télécharge les modèles libres et fabrique des pages artificielles.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:34
@ Description: À lancer une fois avant comparer.py
"""
import hashlib
import random
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from bancs.ocr.lire import MOTEURS

RACINE = Path(__file__).parents[2]
MODELES = Path(__file__).parent / "modeles"
ARTIFICIELLES = RACINE / "donnees-privees" / "artificielles"

# Versions figées par commit et vérifiées par empreinte : un fichier modifié en ligne est refusé
_TESSDATA = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/e12c65a915945e4c28e237a9b52bc4a8f39a0cec"
_POLICES = "https://raw.githubusercontent.com/google/fonts/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl"
FICHIERS = {
    "fra.traineddata": (
        f"{_TESSDATA}/fra.traineddata",
        "907743d98915c91a3906dfbf6e48b97598346698fe53aaa797e1a064ffcac913",
    ),
    "Caveat.ttf": (
        f"{_POLICES}/caveat/Caveat%5Bwght%5D.ttf",
        "0bdb6b660482d31531b3945849fba5916b3ef8695da7024a9e6b9ee3c4157988",
    ),
    "ReenieBeanie.ttf": (
        f"{_POLICES}/reeniebeanie/ReenieBeanie.ttf",
        "0ea608aa325bf9e11c9590cc0b63dcf7cd215e270784f1ebbe6fad4927b31ff8",
    ),
    "NothingYouCouldDo.ttf": (
        f"{_POLICES}/nothingyoucoulddo/NothingYouCouldDo.ttf",
        "1daf8cf79076bf59c5a9117b5efd6ecea35e57a05ef127fe4f95b072b8a5245d",
    ),
}


def telecharger() -> None:
    """
    Récupère les modèles et polices absents.

    @throws SystemExit si un fichier ne correspond pas à l'empreinte attendue
    """
    MODELES.mkdir(exist_ok=True)
    for nom, (url, empreinte) in FICHIERS.items():
        chemin = MODELES / nom
        if not chemin.exists():
            with urllib.request.urlopen(url, timeout=60) as reponse:  # noqa: S310 (adresses https fixes)
                chemin.write_bytes(reponse.read())
        if hashlib.sha256(chemin.read_bytes()).hexdigest() != empreinte:
            raise SystemExit(f"{nom} ne correspond pas à l'empreinte attendue : supprimez-le et vérifiez la source")


def fabriquer_page(police: Path, graine: int) -> tuple[Image.Image, str]:
    """
    Dessine une page de cahier plausible.

    @param police - police imitant l'écriture
    @param graine - rend la page reproductible
    @returns l'image et le texte exact qu'elle contient
    """
    hasard = random.Random(graine)  # noqa: S311 (aucun usage de sécurité)
    image = Image.new("RGB", (1200, 1600), (244, 240, 228))
    dessin = ImageDraw.Draw(image)
    for y in range(120, 1600, 90):
        dessin.line([(0, y), (1200, y)], fill=(170, 190, 220), width=2)

    lignes = []
    for i in range(12):
        nombre, prix = hasard.randint(1, 9), hasard.choice([250, 500, 1500, 7500, 15000, 22500])
        client = hasard.choice(["Awa", "Koffi", "Rachida", "Sossou", "Mama Bio"])
        article = hasard.choice(["riz", "huile", "savon", "sucre", "maïs"])
        ligne = f"{client} {nombre} {article} {nombre * prix:,}".replace(",", " ")
        if hasard.random() < 0.4:
            ligne += f" reste {prix:,}".replace(",", " ")
        lignes.append(ligne)
        taille = ImageFont.truetype(str(police), hasard.randint(62, 72))
        position = (50 + hasard.randint(0, 25), 195 + i * 90 + hasard.randint(-5, 5))
        dessin.text(position, ligne, font=taille, fill=(30, 40, 110), anchor="ls")

    # Défauts d'une photo au téléphone : page de travers, léger flou, compression
    image = image.rotate(hasard.uniform(-1.5, 1.5), expand=True, fillcolor=(90, 80, 70), resample=Image.Resampling.BICUBIC)
    return image.filter(ImageFilter.GaussianBlur(0.8)), "\n".join(lignes)


def main() -> None:
    """Télécharge, puis écrit deux pages par police avec leur vérité."""
    telecharger()
    ARTIFICIELLES.mkdir(parents=True, exist_ok=True)
    for rang, police in enumerate(sorted(MODELES.glob("*.ttf"))):
        for numero in (1, 2):
            image, verite = fabriquer_page(police, graine=10 * rang + numero)
            base = ARTIFICIELLES / f"{police.stem}-{numero}"
            image.save(base.with_suffix(".jpg"), quality=80)
            base.with_suffix(".txt").write_text(verite, encoding="utf-8")
    # Construire chaque moteur télécharge ses modèles : la première comparaison ne sera pas ralentie
    for nom, construire in MOTEURS.items():
        construire()
        print(f"{nom} prêt", flush=True)
    print(f"Pages artificielles prêtes dans {ARTIFICIELLES.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
