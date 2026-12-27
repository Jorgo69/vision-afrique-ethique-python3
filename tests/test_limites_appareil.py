"""
Limites par appareil et par adresse (T-12 phase 3).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 23:33
@ Description: Adresse partagée, création en masse, file accaparée

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 08:57
"""
import asyncio
import threading

import pytest
from httpx import ASGITransport, AsyncClient

from services.appareil import creer_numero

ADRESSE, AILLEURS = "10.0.0.1", "10.0.0.2"


def ouvrir(adresse=ADRESSE, numero=None):
    """Ouvre un client qui appelle depuis cette adresse, avec ou sans numéro d'appareil."""
    from app import app

    entetes = {"X-Device-ID": numero} if numero else {}
    return AsyncClient(transport=ASGITransport(app=app, client=(adresse, 1)), base_url="http://test", headers=entetes)


async def appeler(nombre=1, adresse=ADRESSE, numero=None, methode="GET", chemin="/face/tokenize"):
    """Envoie des demandes et renvoie leurs statuts. 405 veut dire que toutes les limites sont passées."""
    async with ouvrir(adresse, numero) as appelant:
        return [(await appelant.request(methode, chemin)).status_code for _ in range(nombre)]


async def analyser(contenu, adresse=ADRESSE, numero=None):
    """Envoie une image à analyser et renvoie le statut."""
    async with ouvrir(adresse, numero) as appelant:
        return (await appelant.post("/face/tokenize", files={"image": ("a.jpg", contenu, "image/jpeg")})).status_code


# ============================================
# Débit
# ============================================

async def test_deux_appareils_a_la_meme_adresse(client):
    """Le premier épuise ses 30 demandes, le second garde les siennes, et un appelant sans numéro aussi."""
    premier, second = creer_numero(), creer_numero()
    assert await appeler(31, numero=premier) == [405] * 30 + [429]
    assert await appeler(30, numero=second) == [405] * 30
    assert await appeler(30) == [405] * 30


async def test_appareil_suivi_quand_il_change_d_adresse(client):
    """Passer du Wi-Fi au réseau mobile ne remet pas le compteur à zéro."""
    numero = creer_numero()
    await appeler(30, numero=numero)
    assert await appeler(adresse=AILLEURS, numero=numero) == [429]


async def test_total_par_adresse(client):
    """300 demandes par minute au plus pour une adresse, quel que soit le nombre d'appareils."""
    for _ in range(10):
        assert await appeler(30, numero=creer_numero()) == [405] * 30
    assert await appeler(numero=creer_numero()) == [429]
    assert await appeler(adresse=AILLEURS, numero=creer_numero()) == [405]
    assert await appeler(chemin="/health") == [200]


async def test_numeros_faux_comptes_dans_le_total(client):
    """Essayer des numéros au hasard finit bloqué, sans prendre les demandes du vrai voisin avant cela."""
    assert await appeler(299, numero="faux") == [401] * 299
    assert await appeler(2) == [405, 429]


async def test_creation_en_masse(client):
    """20 appareils par heure et par adresse, sans toucher aux autres routes."""
    assert await appeler(21, methode="POST", chemin="/appareils") == [201] * 20 + [429]
    assert await appeler() == [405]
    assert await appeler(adresse=AILLEURS, methode="POST", chemin="/appareils") == [201]


async def test_creation_possible_apres_blocage_sans_numero(client):
    """Une application bloquée par ses voisins sans numéro peut toujours en obtenir un, et repartir."""
    await appeler(31)
    assert await appeler(methode="POST", chemin="/appareils") == [201]


async def test_delai_de_creation_en_heures(client):
    """Le délai annoncé pour la création va jusqu'à une heure, pas une minute."""
    async with ouvrir() as appelant:
        for _ in range(20):
            await appelant.post("/appareils")
        assert 3000 < int((await appelant.post("/appareils")).headers["retry-after"]) <= 3600


# ============================================
# Places dans la file
# ============================================

@pytest.fixture
def modele_bloque(client, monkeypatch):
    """Analyse qui attend le signal, ou 10 s au plus."""
    liberer = threading.Event()

    class Modele:
        """Reste dans l'analyse jusqu'au signal."""

        def detecter(self, image):
            """Attend, puis ne trouve aucun visage."""
            liberer.wait(10)
            return []

    monkeypatch.setattr("services.face_extractor._get_model", Modele)
    yield liberer
    liberer.set()


async def occuper(contenu, nombre, **appelant):
    """Lance des analyses qui restent dans la file."""
    taches = [asyncio.create_task(analyser(contenu, **appelant)) for _ in range(nombre)]
    await asyncio.sleep(0.1)
    assert not any(tache.done() for tache in taches)
    return taches


async def test_trois_places_par_appareil(client, modele_bloque, sample_image_bytes):
    """La 4e analyse d'un appareil est refusée, celle de son voisin attend son tour."""
    premier, second = creer_numero(), creer_numero()
    taches = await occuper(sample_image_bytes, 3, numero=premier)
    assert await asyncio.wait_for(analyser(sample_image_bytes, numero=premier), 2) == 503
    taches += await occuper(sample_image_bytes, 1, numero=second)
    taches += await occuper(sample_image_bytes, 3)
    assert await asyncio.wait_for(analyser(sample_image_bytes), 2) == 503

    modele_bloque.set()
    assert await asyncio.gather(*taches) == [400] * 7
    # Les places sont bien rendues
    assert await analyser(sample_image_bytes, numero=premier) == 400


async def test_quinze_places_par_adresse(client, modele_bloque, sample_image_bytes):
    """Même avec beaucoup d'appareils, une adresse laisse toujours 6 places aux autres."""
    taches = []
    for _ in range(5):
        taches += await occuper(sample_image_bytes, 3, numero=creer_numero())
    assert await asyncio.wait_for(analyser(sample_image_bytes, numero=creer_numero()), 2) == 503
    for _ in range(2):
        taches += await occuper(sample_image_bytes, 3, adresse=AILLEURS, numero=creer_numero())
    # La file entière est pleine : même une troisième adresse attend
    assert await asyncio.wait_for(analyser(sample_image_bytes, adresse="10.0.0.3"), 2) == 503
    modele_bloque.set()
    assert await asyncio.gather(*taches) == [400] * 21


def test_places_ne_gardent_aucune_trace():
    """Une fois la place rendue, l'appelant disparaît de la mémoire, même après une erreur ou un refus."""
    from services import execution

    with pytest.raises(KeyError), execution.place_d_analyse("appareil:x", "adresse:y"):
        raise KeyError
    with execution.place_d_analyse("a", "b"), execution.place_d_analyse("a", "b"), execution.place_d_analyse("a", "b"):
        with pytest.raises(execution.FilePleine), execution.place_d_analyse("a", "b"):
            pass
        assert execution.places_prises() == 3
    assert execution.places_prises() == 0 and not execution._par_cle


@pytest.mark.parametrize("nom", ["DEBIT_PAR_MINUTE_ADRESSE", "APPAREILS_PAR_HEURE", "PLACES_PAR_APPELANT", "PLACES_PAR_ADRESSE"])
def test_reglages_a_zero_refuses(monkeypatch, nom):
    """Une limite à zéro bloquerait tout le monde : refus au démarrage."""
    from core.config import ConfigurationRefusee, charger_settings

    monkeypatch.setenv(nom, "0")
    with pytest.raises(ConfigurationRefusee, match=nom):
        charger_settings(env_file=None)
