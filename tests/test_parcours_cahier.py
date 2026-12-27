"""
Cahier par l'API : saisir, corriger, valider, lire les comptes (T-05 phase 3).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:25
@ Description: Parcours complet, refus, renvois après une coupure

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:47
"""
import asyncio
import csv
import datetime as dt
import io
import sqlite3
from collections.abc import Callable
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from httpx import AsyncClient

from api.ecriture_cahier import maintenant
from tests.outils_cahier import AUJOURD_HUI, Cahier, erreur, vente

pytestmark = pytest.mark.usefixtures("base_cahier")

async def test_parcours_complet(cahier: Cahier) -> None:
    """Le zéro oublié est signalé, corrigé par le commerçant, puis la page entre dans les comptes."""
    page = await cahier.saisir(vente(total=3000, paye=None, reste=None), {"type": "remboursement", "date": AUJOURD_HUI, "client": "Bio", "montant": 5000})
    premiere = page["lignes"][0]
    assert {"raison": "calcul_faux", "champ": "total", "a_corriger": False} in premiere["constats"]
    assert premiere["suggestions"] == [{"champ": "total", "valeur": 30000}]
    # Une suggestion n'est jamais appliquée seule
    assert premiere["ligne"]["total"] == 3000
    assert (await cahier.lire("/ecritures")).json() == {"ecritures": [], "suivant": None}

    lignes = [vente(), page["lignes"][1]["ligne"]]
    corrigee = await cahier.agir("PUT", f"/pages/{page['id']}", {"version": 1, "lignes": lignes, "total": 30000})
    assert corrigee.status_code == 200, corrigee.text
    page = corrigee.json()
    assert (page["version"], page["somme"], page["raisons_page"]) == (2, 30000, [])
    assert [ligne["constats"] for ligne in page["lignes"]] == [[], []]
    assert (await cahier.lire(f"/pages/{page['id']}")).json() == page
    assert [p["id"] for p in (await cahier.lire("/pages")).json()["pages"]] == [page["id"]]

    validee = await cahier.valider(page)
    assert validee.status_code == 201
    assert [e["numero"] for e in validee.json()["ecritures"]] == [1, 2]
    assert (await cahier.lire("/pages")).json() == {"pages": []}
    assert (await cahier.lire("/ecritures")).json()["ecritures"] == validee.json()["ecritures"]
    assert (await cahier.lire("/dettes")).json() == {
        "dettes": [{"client": "Awa", "montant": 10000}, {"client": "Bio", "montant": -5000}],
        "total": 5000,
    }


async def test_corriger_et_annuler(cahier: Cahier) -> None:
    """Les deux versions restent visibles, et seules les lignes actives comptent."""
    await cahier.valider(await cahier.saisir(vente(), vente(client="AWA "), vente(client="Hawa")))
    correction = await cahier.agir(
        "POST", "/ecritures/1/correction", {"ligne": vente(paye=30000, reste=0), "motif": "Awa avait tout payé"}
    )
    assert correction.status_code == 201, correction.text
    assert [(e["type"], e["numero"]) for e in correction.json()["ecritures"]] == [("annulation", 4), ("inscription", 5)]
    assert (await cahier.agir("POST", "/ecritures/3/annulation", {"motif": "comptée deux fois"})).status_code == 201

    journal = (await cahier.lire("/ecritures")).json()["ecritures"]
    assert [e.get("annulee_par") for e in journal] == [4, None, 6, None, None, None]
    assert journal[4]["remplace"] == 1
    assert journal[3]["motif"] == "Awa avait tout payé"
    # « AWA » et « Awa » : la même cliente, sous le dernier nom écrit
    assert (await cahier.lire("/dettes")).json()["dettes"] == [{"client": "Awa", "montant": 10000}]
    # Une ligne déjà annulée ne se corrige plus
    for numero in (1, 3, 4, 99):
        reponse = await cahier.agir("POST", f"/ecritures/{numero}/annulation", {"motif": "encore"})
        assert erreur(reponse) == (409, "ENTRY_NOT_ACTIVE")


async def test_validation_refusee_avec_ses_raisons(cahier: Cahier) -> None:
    """L'application sait quelle ligne montrer, et si elle doit être corrigée ou seulement acceptée."""
    rabais = await cahier.saisir(vente(), vente(total=28000, paye=28000, reste=0))
    refus = await cahier.valider(rabais, accepter=False)
    assert erreur(refus) == (422, "VALIDATION_REFUSED")
    detail = refus.json()["detail"]["error"]
    assert detail["ligne"] == 2
    assert detail["constats"] == [{"raison": "calcul_faux", "champ": "total", "a_corriger": False}]
    # Un refus ne laisse rien : le rabais peut encore être accepté
    assert (await cahier.valider(rabais)).status_code == 201

    faux = await cahier.saisir(vente(paye=1))
    detail = (await cahier.valider(faux)).json()["detail"]["error"]
    assert (detail["ligne"], detail["constats"][0]["a_corriger"]) == (1, True)

    page = await cahier.saisir(vente(client="Bio"), total=99)
    detail = (await cahier.valider(page, accepter=False)).json()["detail"]["error"]
    assert (detail["ligne"], detail["raisons_page"]) == (None, ["total_faux"])
    assert (await cahier.agir("POST", f"/pages/{page['id']}/validation", {"version": 1, "acceptes": []})).status_code == 422
    assert len((await cahier.lire("/ecritures")).json()["ecritures"]) == 2


async def test_version_ancienne_refusee(cahier: Cahier) -> None:
    """On ne valide ni ne remplace une page changée entre-temps, et jamais deux fois la même."""
    page = await cahier.saisir(vente())
    assert (await cahier.agir("PUT", f"/pages/{page['id']}", {"version": 1, "lignes": [vente(client="Bio")]})).status_code == 200
    assert erreur(await cahier.valider(page)) == (409, "PAGE_CHANGED")
    assert erreur(await cahier.agir("PUT", f"/pages/{page['id']}", {"version": 1, "lignes": [vente()]})) == (409, "PAGE_CHANGED")
    page["version"] = 2
    assert (await cahier.valider(page)).status_code == 201
    for reponse in (
        await cahier.valider(page),
        await cahier.agir("DELETE", f"/pages/{page['id']}"),
        await cahier.agir("PUT", f"/pages/{page['id']}", {"version": 2, "lignes": [vente()]}),
        await cahier.lire(f"/pages/{page['id']}"),
    ):
        assert erreur(reponse) == (409, "PAGE_ALREADY_VALIDATED")
    assert len((await cahier.lire("/ecritures")).json()["ecritures"]) == 1


async def test_renvoi_apres_une_coupure(cahier: Cahier) -> None:
    """Chaque action renvoyée donne la même réponse, et compte une seule fois."""
    actions: list[tuple[str, str, Any]] = [("POST", "/pages", {"lignes": [vente()]})]
    premiere = (await cahier.agir(*actions[0], cle="action-page-1")).json()
    accord = {"version": 1, "acceptes": [[]]}
    actions += [
        ("POST", f"/pages/{premiere['id']}/validation", accord),
        ("POST", "/ecritures/1/correction", {"ligne": vente(client="Bio"), "motif": "nom"}),
        ("POST", "/ecritures/3/annulation", {"motif": "doublon"}),
    ]
    for i, action in enumerate(actions):
        cle = f"action-page-{i + 1}"
        recues = await asyncio.gather(*(cahier.agir(*action, cle=cle) for _ in range(3)))
        assert {r.status_code for r in recues} == {201}
        assert len({r.text for r in recues}) == 1
        assert all(r.headers["cache-control"] == "no-store" for r in recues)
        assert sum("idempotent-replayed" in r.headers for r in recues) == (3 if i == 0 else 2)
    assert len((await cahier.lire("/ecritures")).json()["ecritures"]) == 4
    # La même clé pour autre chose, ou pour la même chose ailleurs
    for action in (("POST", "/pages", {"lignes": [vente(total=1)]}), ("POST", "/ecritures/1/annulation", {"motif": "x"})):
        assert erreur(await cahier.agir(*action, cle="action-page-1")) == (422, "IDEMPOTENCY_KEY_REUSED")
    # Même contenu, mais pour une autre écriture
    reponse = await cahier.agir("POST", "/ecritures/1/annulation", {"motif": "doublon"}, cle="action-page-4")
    assert erreur(reponse) == (422, "IDEMPOTENCY_KEY_REUSED")


async def test_jeter_une_page(cahier: Cahier) -> None:
    """Une page jetée disparaît, et la réponse vide se renvoie aussi."""
    page = await cahier.saisir(vente())
    for _ in range(2):
        reponse = await cahier.agir("DELETE", f"/pages/{page['id']}", cle="jeter-la-page")
        assert (reponse.status_code, reponse.content) == (204, b"")
    assert erreur(await cahier.lire(f"/pages/{page['id']}")) == (404, "PAGE_NOT_FOUND")


@pytest.mark.parametrize("cle", [None, "court", "avec espace", "é" * 10, "x" * 129])
async def test_cle_d_idempotence_exigee(cahier: Cahier, cle: str | None) -> None:
    """Sans elle, un renvoi compterait deux fois."""
    entetes: dict[str, bytes] = {"Authorization": f"Bearer {cahier.cle}".encode()}
    if cle is not None:
        entetes["Idempotency-Key"] = cle.encode()
    reponse = await cahier.client.post(f"/cahiers/{cahier.id}/pages", json={"lignes": [vente()]}, headers=entetes)
    assert erreur(reponse) == (400, "IDEMPOTENCY_KEY_REQUIRED")


async def test_page_d_un_autre_cahier(client: AsyncClient, cahier: Cahier) -> None:
    """Ni la clé d'un autre, ni sa propre clé ne donnent accès à la page d'un autre (F-07)."""
    page = await cahier.saisir(vente())
    await cahier.valider(await cahier.saisir(vente(client="Bio")))
    cree = (await client.post("/cahiers")).json()
    voisin = Cahier(client, cree["id"], cree["cle"])
    for reponse in (
        await voisin.lire(f"/pages/{page['id']}"),
        await voisin.agir("PUT", f"/pages/{page['id']}", {"version": 1, "lignes": [vente()]}),
        await voisin.agir("DELETE", f"/pages/{page['id']}"),
        await voisin.valider(page),
    ):
        assert erreur(reponse) == (404, "PAGE_NOT_FOUND")
    intrus = Cahier(client, cahier.id, voisin.cle)
    for suite in ("/pages", f"/pages/{page['id']}", "/ecritures", "/dettes", "/export.csv"):
        assert erreur(await intrus.lire(suite)) == (404, "NOTEBOOK_NOT_FOUND")
    assert erreur(await intrus.agir("POST", "/ecritures/1/annulation", {"motif": "x"})) == (404, "NOTEBOOK_NOT_FOUND")
    assert (await cahier.lire(f"/pages/{page['id']}")).json() == page


async def test_journal_par_morceaux(cahier: Cahier) -> None:
    """Les morceaux se suivent sans trou ni doublon."""
    await cahier.valider(await cahier.saisir(*(vente() for _ in range(5))))
    numeros, apres = [], 0
    while apres is not None:
        morceau = (await cahier.lire("/ecritures", params={"apres": apres, "limite": 2})).json()
        numeros += [e["numero"] for e in morceau["ecritures"]]
        apres = morceau["suivant"]
    assert numeros == [1, 2, 3, 4, 5]
    # Un morceau qui finit juste à la fin n'annonce pas de suite
    assert (await cahier.lire("/ecritures", params={"limite": 5})).json()["suivant"] is None
    assert (await cahier.lire("/ecritures", params={"apres": 99})).json() == {"ecritures": [], "suivant": None}


async def test_export(cahier: Cahier) -> None:
    """Le fichier contient les lignes actives, et une formule y est inoffensive (F-05)."""
    await cahier.valider(await cahier.saisir(vente(client='=HYPERLINK("http://x";"clic")')))
    reponse = await cahier.lire("/export.csv")
    assert reponse.headers["content-type"] == "text/csv; charset=utf-8"
    assert reponse.headers["cache-control"] == "no-store"
    (ligne,) = csv.DictReader(io.StringIO(reponse.content.decode("utf-8-sig"), newline=""), delimiter=";")
    assert ligne["Client"].startswith("'=HYPERLINK")


async def test_date_et_heure_du_serveur(cahier: Cahier, monkeypatch: pytest.MonkeyPatch) -> None:
    """Le jour d'envoi est celui du premier envoi, au Bénin, même si la page est validée plus tard (F-04)."""
    assert maintenant().utcoffset() == dt.timedelta(hours=1)
    # 23 h 30 à Londres le 9 : déjà le 10 à Cotonou
    minuit = dt.datetime(2026, 11, 9, 23, 30, tzinfo=dt.UTC)

    def horloge(jours: int) -> Callable[[], dt.datetime]:
        """@returns une horloge avancée de quelques jours"""
        return lambda: (minuit + dt.timedelta(days=jours)).astimezone(ZoneInfo("Africa/Porto-Novo"))

    monkeypatch.setattr("api.endpoints.pages.maintenant", horloge(0))
    monkeypatch.setattr("api.ecriture_cahier.maintenant", horloge(3))
    page = await cahier.saisir(vente(date="2026-11-10"))
    assert (page["date_envoi"], page["lignes"][0]["constats"]) == ("2026-11-10", [])
    page = (await cahier.agir("PUT", f"/pages/{page['id']}", {"version": 1, "lignes": [vente(date="2026-11-10")]})).json()
    (ecriture,) = (await cahier.valider(page)).json()["ecritures"]
    assert page["date_envoi"] == ecriture["date_envoi"] == "2026-11-10"
    assert ecriture["signature"]["moment"] == "2026-11-13T00:30:00+01:00"


async def test_limites(cahier: Cahier, monkeypatch: pytest.MonkeyPatch) -> None:
    """Trop de lignes, trop de pages en attente, cahier plein : refus clair."""
    assert (await cahier.agir("POST", "/pages", {"lignes": [vente()] * 101})).status_code == 422
    assert (await cahier.agir("POST", "/pages", {"lignes": []})).status_code == 422
    monkeypatch.setattr("cahier.stockage.pages.BROUILLONS_MAX", 2)
    page, _ = await cahier.saisir(vente(), vente()), await cahier.saisir(vente())
    assert erreur(await cahier.agir("POST", "/pages", {"lignes": [vente()]})) == (409, "TOO_MANY_DRAFTS")
    monkeypatch.setattr("cahier.service.ECRITURES_MAX", 1)
    assert erreur(await cahier.valider(page)) == (409, "NOTEBOOK_FULL")
    # Rien n'a changé : la page attend toujours
    assert len((await cahier.lire("/pages")).json()["pages"]) == 2


async def test_journal_falsifie(cahier: Cahier, base_cahier: Path, lignes: list[str]) -> None:
    """L'API refuse d'afficher ou de prolonger des comptes modifiés dans son dos (F-03)."""
    await cahier.valider(await cahier.saisir(vente()))
    page = await cahier.saisir(vente())
    connexion = sqlite3.connect(base_cahier)
    connexion.executescript(
        "DROP TRIGGER ecritures_non_modifiables; UPDATE ecritures SET contenu = replace(contenu, '30000', '90000');"
    )
    connexion.close()
    for reponse in (await cahier.lire("/dettes"), await cahier.lire("/export.csv"), await cahier.valider(page)):
        assert erreur(reponse) == (500, "JOURNAL_TAMPERED")
    sortie = "".join(lignes)
    assert "falsifié" in sortie and "Awa" not in sortie


async def test_aucun_nom_ni_montant_dans_les_journaux(cahier: Cahier, lignes: list[str]) -> None:
    """Les journaux techniques ne disent rien des clients, même en cas de refus."""
    page = await cahier.saisir(vente(client="Adjoke", total=31337))
    await cahier.valider(page)
    await cahier.agir("POST", "/pages", {"lignes": [vente(client="Adjoke", total="31337")]})
    await cahier.lire("/dettes")
    sortie = "".join(lignes)
    assert "Demande terminée" in sortie
    assert "Adjoke" not in sortie and "31337" not in sortie and cahier.id not in sortie
