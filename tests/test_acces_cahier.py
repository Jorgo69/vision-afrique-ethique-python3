"""
Accès au cahier : clé, code de secours, suppression (F-07, T-05).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:19
@ Description: Croisements entre cahiers, secrets jamais gardés ni journalisés

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 11:04
"""
import re
from itertools import product
from pathlib import Path

import pytest
from httpx import AsyncClient, Response

from cahier.stockage.acces import ALPHABET, Ouverture, _normaliser

pytestmark = pytest.mark.usefixtures("base_cahier")


async def creer(client: AsyncClient) -> dict[str, str]:
    """@returns l'identifiant, la clé et le code d'un cahier neuf"""
    reponse = await client.post("/cahiers")
    assert reponse.status_code == 201
    assert reponse.headers["cache-control"] == "no-store"
    return reponse.json()


def porteur(cle: str) -> dict[str, str]:
    """@returns l'en-tête qui présente une clé"""
    return {"Authorization": f"Bearer {cle}"}


def code(reponse: Response) -> tuple[int, str]:
    """@returns le statut et le code d'erreur"""
    return reponse.status_code, reponse.json()["detail"]["error"]["code"]


async def ouvre(client: AsyncClient, cahier: str, cle: str) -> bool:
    """@returns True si la clé ouvre ce cahier. Change son code de secours, sans autre effet"""
    return (await client.post(f"/cahiers/{cahier}/secours", headers=porteur(cle))).status_code == 200


async def test_secrets_longs_et_lisibles(client: AsyncClient) -> None:
    """Rien de devinable, et un code qu'on peut recopier à la main."""
    un, autre = await creer(client), await creer(client)
    assert set(un.values()).isdisjoint(autre.values())
    assert len(un["cle"]) == 43
    assert re.fullmatch(f"([{ALPHABET}]{{5}}-){{3}}[{ALPHABET}]{{5}}", un["code_secours"])


async def test_aucun_croisement(client: AsyncClient) -> None:
    """Seule la clé d'un cahier l'ouvre, sur toutes les routes. Refus identique pour un cahier absent."""
    a, b = await creer(client), await creer(client)
    fausses = (b["cle"], a["code_secours"], a["id"], a["cle"][:-1], a["cle"] + "a", a["cle"].swapcase())
    refus = set()
    for (methode, suite), (cahier, cles) in product(
        (("POST", "/cle"), ("POST", "/secours"), ("DELETE", "")),
        ((a["id"], fausses), ("inconnu", (a["cle"],)), (a["id"][:-1], (a["cle"],))),
    ):
        for cle in cles:
            reponse = await client.request(methode, f"/cahiers/{cahier}{suite}", headers=porteur(cle))
            assert reponse.status_code == 404, (methode, suite, cle)
            refus.add(reponse.text)
    # Une seule et même réponse : rien ne dit quels cahiers existent
    assert len(refus) == 1
    assert await ouvre(client, a["id"], a["cle"])


@pytest.mark.parametrize("entete", [{}, {"Authorization": "Bearer "}, {"Authorization": "Basic YTpi"}, {"Authorization": "x"}])
async def test_cle_absente(client: AsyncClient, entete: dict[str, str]) -> None:
    """Sans clé, 401 avant toute recherche. La mettre dans l'adresse ne sert à rien."""
    a = await creer(client)
    reponse = await client.delete(f"/cahiers/{a['id']}?cle={a['cle']}", headers=entete)
    assert code(reponse) == (401, "ACCESS_KEY_REQUIRED")
    assert reponse.headers["www-authenticate"] == "Bearer"


async def test_changer_la_cle(client: AsyncClient) -> None:
    """L'ancienne clé ne marche plus, la nouvelle si, et le code de secours reste bon."""
    a, b = await creer(client), await creer(client)
    reponse = await client.post(f"/cahiers/{a['id']}/cle", headers=porteur(a["cle"]))
    nouvelle = reponse.json()["cle"]
    assert reponse.headers["cache-control"] == "no-store"
    assert not await ouvre(client, a["id"], a["cle"])
    recuperee = await client.post(f"/cahiers/{a['id']}/recuperation", json={"code_secours": a["code_secours"]})
    assert recuperee.status_code == 200
    assert not await ouvre(client, a["id"], nouvelle)
    assert await ouvre(client, a["id"], recuperee.json()["cle"])
    # Le cahier d'un autre garde sa clé
    assert await ouvre(client, b["id"], b["cle"])


async def test_code_de_secours(client: AsyncClient) -> None:
    """Il rouvre le cahier même mal recopié, reste valable, et ne rouvre pas celui d'un autre."""
    a, b = await creer(client), await creer(client)
    bon = a["code_secours"]

    async def recuperer(cahier: str, texte: str) -> Response:
        """Essaie un code."""
        return await client.post(f"/cahiers/{cahier}/recuperation", json={"code_secours": texte})

    assert code(await recuperer(b["id"], bon)) == (404, "NOTEBOOK_NOT_FOUND")
    assert code(await recuperer("inconnu", bon)) == (404, "NOTEBOOK_NOT_FOUND")
    assert code(await recuperer(a["id"], a["cle"])) == (404, "NOTEBOOK_NOT_FOUND")
    # Réponse perdue en route : recommencer marche, et seule la dernière clé ouvre
    cles = [(await recuperer(a["id"], ecrit)).json()["cle"] for ecrit in (bon, bon.lower().replace("-", " "))]
    assert [await ouvre(client, a["id"], cle) for cle in (a["cle"], *cles)] == [False, False, True]
    # « ouvre » a changé le code : l'ancien papier ne marche plus
    assert code(await recuperer(a["id"], bon)) == (404, "NOTEBOOK_NOT_FOUND")


def test_lettres_confondues() -> None:
    """O lu pour 0, I ou L pour 1."""
    assert _normaliser(" o0-iL1 ab") == "00111AB"


async def test_essais_de_secours_limites(client: AsyncClient) -> None:
    """Le onzième essai de l'heure est refusé, même avec un autre appareil et le bon code."""
    a = await creer(client)
    for _ in range(10):
        await client.post(f"/cahiers/{a['id']}/recuperation", json={"code_secours": "FAUX"})
    appareil = (await client.post("/appareils")).json()["device_id"]
    reponse = await client.post(
        f"/cahiers/{a['id']}/recuperation",
        json={"code_secours": a["code_secours"]},
        headers={"X-Device-ID": appareil},
    )
    assert code(reponse) == (429, "TOO_MANY_REQUESTS")
    assert int(reponse.headers["retry-after"]) > 60


async def test_creations_limitees(client: AsyncClient) -> None:
    """Pas plus de 20 cahiers par heure et par adresse."""
    statuts = [(await client.post("/cahiers")).status_code for _ in range(21)]
    assert statuts == [201] * 20 + [429]


async def test_supprimer(client: AsyncClient) -> None:
    """Le cahier disparaît, ses secrets avec, et l'autre reste."""
    a, b = await creer(client), await creer(client)
    reponse = await client.delete(f"/cahiers/{a['id']}", headers=porteur(a["cle"]))
    assert (reponse.status_code, reponse.content) == (204, b"")
    assert code(await client.delete(f"/cahiers/{a['id']}", headers=porteur(a["cle"]))) == (404, "NOTEBOOK_NOT_FOUND")
    recuperation = await client.post(f"/cahiers/{a['id']}/recuperation", json={"code_secours": a["code_secours"]})
    assert recuperation.status_code == 404
    assert await ouvre(client, b["id"], b["cle"])


async def test_secrets_ni_en_base_ni_dans_les_journaux(
    client: AsyncClient, base_cahier: Path, lignes: list[str]
) -> None:
    """Quelqu'un qui copie la base ou lit les journaux n'ouvre aucun cahier."""
    a = await creer(client)
    await client.post(f"/cahiers/{a['id']}/recuperation", json={"code_secours": a["code_secours"]})
    await client.delete(f"/cahiers/{a['id']}", headers=porteur("fausse-cle-tres-visible"))
    sortie = "".join(lignes)
    assert sortie.count("Demande terminée") == 3
    contenu = b"".join(f.read_bytes() for f in base_cahier.parent.iterdir())
    assert a["id"].encode() in contenu
    for secret in (a["cle"], a["code_secours"], a["code_secours"].replace("-", "")):
        assert secret not in sortie
        assert secret.encode() not in contenu
    # L'identifiant non plus : relié à un appareil, il dirait qui ouvre quel cahier
    assert a["id"] not in sortie and "fausse-cle" not in sortie
    assert a["cle"] not in repr(Ouverture(a["id"], a["cle"], a["code_secours"]))


@pytest.mark.parametrize("corps", [{}, {"code_secours": 5}, {"code_secours": "x" * 65}, {"code_secours": "x", "autre": 1}, []])
async def test_demande_mal_formee(client: AsyncClient, corps: object) -> None:
    """Un champ en trop, absent ou du mauvais type est refusé."""
    assert (await client.post("/cahiers/x/recuperation", json=corps)).status_code == 422


async def test_texte_trop_gros(client: AsyncClient) -> None:
    """256 Ko au plus pour du texte, annoncés ou non. Les photos gardent leur propre limite."""

    async def morceaux():  # type: ignore[no-untyped-def]
        """Envoie sans annoncer la taille."""
        for _ in range(300):
            yield b"x" * 1024

    for contenu in (b"x" * (256 * 1024 + 1), morceaux()):
        reponse = await client.post("/cahiers/x/recuperation", content=contenu)
        assert code(reponse) == (413, "REQUEST_TOO_LARGE")


async def test_retrouver_avec_le_seul_code(client):
    """Le papier suffit : il donne le bon cahier et une clé neuve, et l'ancienne ne marche plus."""
    a, b = [(await client.post("/cahiers")).json() for _ in range(2)]
    code = a["code_secours"].lower().replace("-", " ")
    retrouve = (await client.post("/cahiers/recuperation", json={"code_secours": code})).json()
    assert retrouve["id"] == a["id"] and set(retrouve) == {"id", "cle"}
    for cahier, cle, statut in ((a, retrouve["cle"], 200), (a, a["cle"], 404), (b, b["cle"], 200), (b, retrouve["cle"], 404)):
        reponse = await client.get(f"/cahiers/{cahier['id']}/pages", headers={"Authorization": f"Bearer {cle}"})
        assert reponse.status_code == statut
    # Ancien code remplacé : le papier d'avant ne vaut plus rien
    entetes = {"Authorization": f"Bearer {retrouve['cle']}"}
    await client.post(f"/cahiers/{a['id']}/secours", headers=entetes)
    for faux in (a["code_secours"], "", "FAUX", a["id"]):
        refus = await client.post("/cahiers/recuperation", json={"code_secours": faux})
        assert (refus.status_code, refus.json()["detail"]["error"]["code"]) == (404, "NOTEBOOK_NOT_FOUND")


async def test_retrouver_est_limite(client):
    """Dix essais par heure, partagés avec l'autre route de récupération."""
    for n in range(10):
        await client.post(f"/cahiers/{'x/' if n % 2 else ''}recuperation", json={"code_secours": "FAUX"})
    assert (await client.post("/cahiers/recuperation", json={"code_secours": "FAUX"})).status_code == 429
