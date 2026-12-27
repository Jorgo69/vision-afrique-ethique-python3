"""
L'API répond pendant une analyse (E-005).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 15:26
@ Description: Santé disponible, analyses limitées, modèle chargé une seule fois

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 23:33

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 08:57
"""
import asyncio
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest


async def envoyer(client, contenu, numero=None):
    """Envoie une image à analyser, depuis un appareil donné ou sans numéro."""
    entetes = {"X-Device-ID": numero} if numero else {}
    return await client.post("/face/tokenize", files={"image": ("a.jpg", contenu, "image/jpeg")}, headers=entetes)


async def test_sante_repond_pendant_une_analyse(client, monkeypatch, sample_image_bytes):
    """/health répond alors que l'analyse n'est pas finie."""
    commencee, liberer = threading.Event(), threading.Event()

    class ModeleLent:
        """Reste dans l'analyse jusqu'au signal, ou 3 s pour ne jamais bloquer la suite de tests."""

        def detecter(self, image):
            """Signale le début, puis attend."""
            commencee.set()
            liberer.wait(3)
            return []

    monkeypatch.setattr("services.face_extractor._get_model", ModeleLent)
    analyse = asyncio.create_task(envoyer(client, sample_image_bytes))
    try:
        # Le signal vient d'un autre fil : asyncio.Event ne conviendrait pas
        while not commencee.is_set():  # noqa: ASYNC110
            await asyncio.sleep(0.01)
        reponse = await client.get("/health")
        assert reponse.status_code == 200
        # Si l'analyse est déjà finie, c'est que /health a dû l'attendre
        assert not analyse.done()
    finally:
        liberer.set()
        assert (await analyse).status_code == 400


async def test_analyses_limitees(client, monkeypatch, sample_image_bytes):
    """Les demandes simultanées attendent leur tour au lieu d'étouffer le processeur, et aboutissent toutes."""
    en_cours, maximum, verrou = 0, 0, threading.Lock()

    class ModeleCompteur:
        """Compte les analyses qui se chevauchent."""

        def detecter(self, image):
            """Dure assez longtemps pour qu'un chevauchement se voie."""
            nonlocal en_cours, maximum
            with verrou:
                en_cours += 1
                maximum = max(maximum, en_cours)
            time.sleep(0.05)
            with verrou:
                en_cours -= 1
            return []

    monkeypatch.setattr("services.face_extractor._get_model", ModeleCompteur)
    from services.appareil import creer_numero

    # 5 appareils différents : un seul n'a droit qu'à 3 places
    reponses = await asyncio.gather(*(envoyer(client, sample_image_bytes, creer_numero()) for _ in range(5)))
    assert [r.json()["detail"]["error"]["code"] for r in reponses] == ["NO_FACE_DETECTED"] * 5
    assert maximum == 1


def test_modele_charge_une_seule_fois(monkeypatch):
    """Plusieurs premières demandes en même temps ne chargent pas plusieurs fois les modèles."""
    from services import face_extractor

    chargements = []

    class FauxChargement:
        """Remplace le chargement réel, volontairement lent."""

        def __init__(self):
            """Note le chargement."""
            chargements.append(self)
            time.sleep(0.05)

    monkeypatch.setattr(face_extractor, "MODELE", None)
    monkeypatch.setattr(face_extractor, "YuNetSFace", FauxChargement)
    with ThreadPoolExecutor(4) as executeur:
        modeles = [f.result() for f in [executeur.submit(face_extractor._get_model) for _ in range(4)]]
    assert len(chargements) == 1
    assert all(modele is modeles[0] for modele in modeles)


@pytest.mark.parametrize("valeur", ["0", "-1", "beaucoup"])
def test_reglage_invalide_refuse(monkeypatch, valeur):
    """Zéro analyse simultanée bloquerait tout : refusé au démarrage."""
    from core.config import ConfigurationRefusee, charger_settings

    monkeypatch.setenv("ANALYSES_SIMULTANEES", valeur)
    with pytest.raises(ConfigurationRefusee, match="ANALYSES_SIMULTANEES"):
        charger_settings(env_file=None)
