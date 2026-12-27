"""
Ce que l'API accepte et signale dans une page saisie.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:47
@ Description: Saisies mal formées, valeurs à confirmer, page saisie deux fois, noms proches
"""
from typing import Any

import pytest

from tests.outils_cahier import Cahier, erreur, vente

pytestmark = pytest.mark.usefixtures("base_cahier")


@pytest.mark.parametrize(
    "champs",
    [
        {"total": -1}, {"total": 10.5}, {"total": "30000"}, {"total": True}, {"total": 10**12}, {"quantite": 2},
        {"quantite": "0"}, {"quantite": "1.2345"}, {"quantite": "-1"}, {"quantite": "9999999"}, {"date": 0}, {"date": "27/12/2026"},
        {"date": "2026-12-27T10:00:00"}, {"client": "  "}, {"client": "x" * 201}, {"client": "\ud800"}, {"prix_unitaire": 5},
        {"montant": 5}, {"type": "don"}, {"illisibles": ["client"]}, {"client": None, "illisibles": ["montant"]},
    ],
)  # fmt: skip
async def test_saisie_mal_formee(cahier: Cahier, champs: dict[str, Any]) -> None:
    """Une valeur douteuse est refusée, jamais arrondie ni devinée."""
    import json

    entetes = {"Authorization": f"Bearer {cahier.cle}", "Idempotency-Key": "saisie-douteuse", "Content-Type": "application/json"}
    corps = json.dumps({"lignes": [vente(**champs)]})
    reponse = await cahier.client.post(f"/cahiers/{cahier.id}/pages", content=corps, headers=entetes)
    assert reponse.status_code == 422, reponse.text
    assert (await cahier.lire("/pages")).json() == {"pages": []}


async def test_refus_sans_recopier_la_saisie(cahier: Cahier) -> None:
    """Une erreur 422 dit où regarder, sans renvoyer ce qui a été écrit, même un nom de champ illisible (E-019)."""
    reponse = await cahier.agir("POST", "/pages", {"lignes": [vente(client="Adjoke", total=-31337)]})
    assert reponse.json()["detail"][0]["loc"][-1] == "total"
    assert "Adjoke" not in reponse.text and "31337" not in reponse.text
    entetes = {"Authorization": f"Bearer {cahier.cle}", "Idempotency-Key": "champ-illisible", "Content-Type": "application/json"}
    reponse = await cahier.client.post(f"/cahiers/{cahier.id}/pages", content=b'{"\\ud800": 1}', headers=entetes)
    assert reponse.status_code == 422


async def test_illisible_et_quantite_decimale(cahier: Cahier) -> None:
    """Un champ illisible revient tel quel, avec une suggestion, et 2,5 kg reste exact."""
    page = await cahier.saisir(
        vente(prix=None, illisibles=["prix"], quantite="2,5", total=1000, paye=1000, reste=0),
        total_illisible=True,
    )
    (ligne,) = page["lignes"]
    assert (ligne["ligne"]["illisibles"], ligne["ligne"]["quantite"], ligne["ligne"]["prix"]) == (["prix"], "2.5", None)
    assert ligne["suggestions"] == [{"champ": "prix", "valeur": 400}]
    assert (page["total"], page["total_illisible"], page["raisons_page"]) == (None, True, ["total_illisible"])
    assert (await cahier.valider(page)).status_code == 201


async def test_valeur_lue_a_confirmer(cahier: Cahier) -> None:
    """Une somme lue par une machine attend un accord, et la page le retient jusqu'au journal (M-14)."""
    page = await cahier.saisir(vente(a_confirmer=["total", "reste"]))
    assert page["lignes"][0]["ligne"]["a_confirmer"] == ["total", "reste"]
    assert [(c["raison"], c["champ"], c["a_corriger"]) for c in page["lignes"][0]["constats"]] == [
        ("lecture_a_confirmer", "reste", False), ("lecture_a_confirmer", "total", False),
    ]
    assert erreur(await cahier.valider(page, accepter=False)) == (422, "VALIDATION_REFUSED")
    (ecriture,) = (await cahier.valider(page)).json()["ecritures"]
    assert len(ecriture["acceptes"]) == 2
    assert (await cahier.lire("/ecritures")).json()["ecritures"][0]["ligne"]["a_confirmer"] == ["total", "reste"]
    # Rien à confirmer sans valeur
    refus = await cahier.agir("POST", "/pages", {"lignes": [vente(total=None, a_confirmer=["total"])]})
    assert refus.status_code == 422


async def test_page_saisie_deux_fois(cahier: Cahier) -> None:
    """La même page revient : alerte, refus sans accord, accord possible, et plus d'alerte si la première est annulée."""
    lignes = [vente(), vente(client="Koffi")]
    premiere, seconde = await cahier.saisir(*lignes), await cahier.saisir(*lignes)
    assert premiere["raisons_page"] == seconde["raisons_page"] == []
    assert (await cahier.valider(premiere)).status_code == 201
    # Validée depuis l'affichage de la seconde : le serveur s'en aperçoit
    refus = await cahier.valider(seconde)
    assert erreur(refus) == (422, "VALIDATION_REFUSED")
    assert refus.json()["detail"]["error"]["raisons_page"] == ["deja_saisie"]
    relue = (await cahier.lire(f"/pages/{seconde['id']}")).json()
    assert relue["raisons_page"] == (await cahier.lire("/pages")).json()["pages"][0]["raisons_page"] == ["deja_saisie"]
    for numero in (1, 2):
        await cahier.agir("POST", f"/ecritures/{numero}/annulation", {"motif": "doublon"})
    assert (await cahier.lire(f"/pages/{seconde['id']}")).json()["raisons_page"] == []
    assert (await cahier.valider(seconde)).status_code == 201
    troisieme = await cahier.saisir(*lignes)
    assert troisieme["raisons_page"] == ["deja_saisie"]
    assert (await cahier.valider(troisieme)).status_code == 201


async def test_client_connu_propose(cahier: Cahier) -> None:
    """« Kofi » propose « Koffi », sans rien changer à la ligne."""
    assert (await cahier.valider(await cahier.saisir(vente(client="Koffi")))).status_code == 201
    page = await cahier.saisir(vente(client="Kofi", total=500, prix=None, quantite=None, paye=500, reste=0))
    assert page["lignes"][0]["ligne"]["client"] == "Kofi"
    assert page["lignes"][0]["suggestions"] == [{"champ": "client", "valeur": "Koffi"}]


async def test_texte_hostile_garde_tel_quel(cahier: Cahier) -> None:
    """Du SQL ou du HTML dans un nom reste un nom (F-05)."""
    hostile = "Awa'); DROP TABLE ecritures;-- <script>alert(1)</script>"
    assert (await cahier.valider(await cahier.saisir(vente(client=hostile)))).status_code == 201
    assert (await cahier.lire("/dettes")).json()["dettes"] == [{"client": hostile, "montant": 10000}]
