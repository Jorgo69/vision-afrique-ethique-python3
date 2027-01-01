"""
Clé d'accès aux routes du visage.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 11:15
@ Description: Aucune route du visage ne répond sans clé, et le reste de l'API n'en demande pas (T-16)

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 18:54
"""
import pytest
from fastapi.routing import APIRoute

from core.config import settings

# Une base neuve : le suivi du parcours et le cahier en ont besoin
pytestmark = pytest.mark.usefixtures("base_cahier")

UNE, AUTRE = "cle-une-reservee-aux-tests", "cle-autre-reservee-aux-tests"


@pytest.fixture
def ferme(monkeypatch):
    """Met deux clés, comme pendant un changement de clé."""
    monkeypatch.setattr(settings, "VISAGE_ACCES", f"{UNE},{AUTRE}")


def routes_du_visage():
    """@returns toutes les adresses qui analysent un visage, celles à venir comprises"""
    from api.endpoints import face, identite, vivant

    return sorted({r.path for routeur in (face.router, vivant.router, identite.router) for r in routeur.routes if isinstance(r, APIRoute)})


def test_toutes_les_routes_sont_vues():
    """Si la liste était vide, le test suivant ne prouverait rien."""
    assert set(routes_du_visage()) == {
        "/face/tokenize", "/face/match", "/face/defis", "/face/guide", "/face/enregistrer", "/face/verifier", "/identite/verifier",
    }


@pytest.mark.parametrize("entete", [None, "", "Bearer", "Bearer ", "Bearer fausse", f"Bearer {UNE}x", f"Bearer {UNE[:-1]}",
                                    f"Bearer {UNE},{AUTRE}", f"Basic {UNE}", UNE, "Bearer cl\u00e9".encode()])
@pytest.mark.parametrize("route", routes_du_visage())
async def test_refus_sans_bonne_cle(client, ferme, route, entete):
    """Refus avant l'analyse. La clé reçue n'est jamais répétée."""
    fichiers = [("image", ("x.jpg", b"x", "image/jpeg"))] * 4 + [("images", ("x.jpg", b"x", "image/jpeg"))] * 4
    donnees = {"token_reference": "x", "challenge": "x"}
    reponse = await client.post(route, headers={} if entete is None else {"Authorization": entete}, files=fichiers, data=donnees)
    assert reponse.status_code == 401
    assert reponse.json()["detail"]["error"]["code"] == "FACE_ACCESS_DENIED"
    assert reponse.headers["www-authenticate"] == "Bearer"
    assert UNE not in reponse.text


@pytest.mark.parametrize("cle", [UNE, AUTRE])
async def test_chaque_cle_ouvre(client, ferme, cle):
    """Les deux clés marchent : on peut en changer sans coupure."""
    assert (await client.post("/face/defis", headers={"Authorization": f"Bearer {cle}"})).status_code == 201


async def test_sans_cle_configuree_tout_reste_ouvert(client):
    """En développement seulement : la configuration l'interdit en production."""
    assert (await client.post("/face/defis")).status_code == 201


async def test_le_cahier_n_en_demande_pas(client, ferme):
    """Un commerçant n'a que la clé de son cahier. Elle n'ouvre pas le visage."""
    cahier = (await client.post("/cahiers")).json()
    entete = {"Authorization": f"Bearer {cahier['cle']}"}
    assert (await client.get(f"/cahiers/{cahier['id']}/dettes", headers=entete)).status_code == 200
    assert (await client.post("/face/defis", headers=entete)).status_code == 401
    assert (await client.get("/health")).status_code == 200
