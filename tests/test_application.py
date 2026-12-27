"""
Page du cahier servie par l'API.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 11:08
@ Description: Fichiers servis, en-têtes de protection, limites (T-15)
"""
import re

import pytest

from api.application import ADRESSE, DOSSIER

FICHIERS = sorted(f.name for f in DOSSIER.iterdir() if f.suffix in {".js", ".css", ".html"})


@pytest.mark.parametrize("nom", ["", *FICHIERS])
async def test_fichier_servi_avec_ses_protections(client, nom):
    """Chaque fichier arrive avec des en-têtes qui empêchent un script glissé de partir avec la clé."""
    reponse = await client.get(f"{ADRESSE}/{nom}")
    assert reponse.status_code == 200
    regles = dict(regle.split(" ", 1) for regle in reponse.headers["content-security-policy"].split("; "))
    assert regles["default-src"] == regles["frame-ancestors"] == regles["base-uri"] == "'none'"
    assert regles["script-src"] == regles["connect-src"] == regles["style-src"] == "'self'"
    assert reponse.headers["x-content-type-options"] == "nosniff"
    assert reponse.headers["referrer-policy"] == "no-referrer"
    assert reponse.headers["cache-control"] == "no-cache"


async def test_adresse_sans_barre_finale(client):
    """L'adresse tapée à la main mène à la page."""
    reponse = await client.get(ADRESSE)
    assert reponse.status_code == 307
    assert reponse.headers["location"].endswith(f"{ADRESSE}/")


@pytest.mark.parametrize(
    "chemin", ["../../app.py", "%2e%2e/%2e%2e/app.py", "..%2f..%2f.env", "%2fetc%2fpasswd", "absent.js", "..%5capp.py"]
)
async def test_rien_hors_du_dossier(client, chemin):
    """Ni le code, ni les secrets, ni un fichier du système."""
    assert (await client.get(f"{ADRESSE}/{chemin}")).status_code == 404


async def test_rien_ne_s_ecrit(client):
    """La page se lit seulement."""
    assert (await client.post(f"{ADRESSE}/")).status_code == 405


async def test_ouvrir_la_page_ne_bloque_pas_l_appareil(client):
    """Les fichiers ne comptent pas dans la limite par appelant, mais comptent dans celle de l'adresse."""
    from app import par_adresse, par_appelant
    from core.config import settings

    for _ in range(settings.DEBIT_PAR_MINUTE + 1):
        assert (await client.get(f"{ADRESSE}/style.css")).status_code == 200
    assert (await client.get("/health")).status_code == 200
    statuts = [(await client.get(f"{ADRESSE}/style.css")).status_code for _ in range(settings.DEBIT_PAR_MINUTE_ADRESSE)]
    assert statuts[-1] == 429
    assert par_adresse is not par_appelant


async def test_une_adresse_voisine_reste_limitee(client):
    """Seule la page est exemptée, pas une adresse qui commence pareil."""
    from core.config import settings

    statuts = [(await client.get("/applications")).status_code for _ in range(settings.DEBIT_PAR_MINUTE + 1)]
    assert statuts[-1] == 429


def test_aucun_texte_insere_comme_du_html():
    """Un nom de client ne doit jamais devenir du code, et rien ne vient d'un autre site."""
    for nom in FICHIERS:
        texte = (DOSSIER / nom).read_text(encoding="utf-8")
        assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function", texte), nom
        assert not re.search(r"https?://|style=", texte), nom
