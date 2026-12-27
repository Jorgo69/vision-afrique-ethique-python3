"""
Suivi du parcours : accord, vie privée, effacement, rapport (T-05 phase 4).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:34
@ Description: Par l'API pour la collecte, sur des visites connues pour le rapport
"""
import json
import sqlite3
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient, Response

from parcours import rapport, stockage
from parcours.evenements import ROUTES, Ecran, EtapeApi, Evenement, Resultat
from services.appareil import creer_numero, forme_courte

pytestmark = pytest.mark.usefixtures("base_cahier")

VENTE = {"type": "vente", "date": "2026-12-27", "client": "Awa Secrete", "article": "riz", "quantite": "2",
         "prix": 15000, "total": 30000, "paye": 20000, "reste": 10000}
type Gardes = Callable[[], list[tuple[Any, ...]]]


@pytest.fixture
def gardes(base_cahier: Path) -> Gardes:
    """@returns de quoi lire la table telle qu'elle est écrite dans le fichier"""

    def lire() -> list[tuple[Any, ...]]:
        """@returns toutes les lignes"""
        connexion = sqlite3.connect(base_cahier)
        try:
            return connexion.execute("SELECT appareil, etape, resultat, minute, duree_ms FROM parcours ORDER BY id").fetchall()
        finally:
            connexion.close()

    return lire


def entetes(accord: str | None = "oui", numero: str | None = None) -> dict[str, str]:
    """@returns les en-têtes d'un appareil, neuf si aucun numéro n'est donné"""
    return {"X-Device-ID": numero or creer_numero()} | ({"X-Suivi-Parcours": accord} if accord is not None else {})


async def utiliser_le_cahier(client: AsyncClient, appareil: dict[str, str]) -> tuple[str, Response]:
    """Crée un cahier, saisit une page, tente une validation refusée. @returns l'id du cahier et la saisie"""
    cree = (await client.post("/cahiers", headers=appareil)).json()
    commun = appareil | {"Authorization": f"Bearer {cree['cle']}"}
    adresse = f"/cahiers/{cree['id']}/pages"
    page = await client.post(adresse, json={"lignes": [VENTE]}, headers=commun | {"Idempotency-Key": "saisie-0001"})
    # Renvoyée après une coupure : la même étape, pas une deuxième
    await client.post(adresse, json={"lignes": [VENTE]}, headers=commun | {"Idempotency-Key": "saisie-0001"})
    refus = await client.post(
        f"{adresse}/{page.json()['id']}/validation", json={"version": 9, "acceptes": [[]]},
        headers=commun | {"Idempotency-Key": "valide-0001"},
    )
    assert (page.status_code, refus.status_code) == (201, 409)
    return cree["id"], page


async def test_etapes_vues_par_l_api(client: AsyncClient, gardes: Gardes) -> None:
    """Chaque étape est notée une fois, avec son résultat."""
    await utiliser_le_cahier(client, entetes())
    assert [(etape, resultat) for _, etape, resultat, _, _ in gardes()] == [
        ("cahier_cree", "reussi"), ("page_saisie", "reussi"), ("page_validee", "refuse"),
    ]
    assert len({ligne[0] for ligne in gardes()}) == 1
    assert all(duree >= 0 and abs(minute - stockage.minute_actuelle()) <= 1 for *_, minute, duree in gardes())


@pytest.mark.parametrize("accord", [None, "non", "", "Oui", "true"])
async def test_sans_accord_rien_n_est_garde(client: AsyncClient, gardes: Gardes, accord: str | None) -> None:
    """Le cahier marche pareil, et aucune étape n'est écrite."""
    appareil = entetes(accord)
    await utiliser_le_cahier(client, appareil)
    reponse = await client.post("/parcours", json={"ecrans": [{"ecran": "ecran_accueil"}]}, headers=appareil)
    assert (reponse.status_code, reponse.json(), gardes()) == (200, {"gardes": 0}, [])


async def test_sans_numero_d_appareil(client: AsyncClient, gardes: Gardes) -> None:
    """Un accord sans numéro ne permet pas de suivre un parcours : rien n'est gardé."""
    seul = {"X-Suivi-Parcours": "oui"}
    await client.post("/cahiers", headers=seul)
    reponse = await client.post("/parcours", json={"ecrans": [{"ecran": "sortie"}]}, headers=seul)
    assert (reponse.json(), gardes()) == ({"gardes": 0}, [])
    assert (await client.delete("/parcours")).json() == {"effaces": 0}


async def test_rien_de_personnel(client: AsyncClient, gardes: Gardes, base_cahier: Path) -> None:
    """Ni cahier, ni nom, ni montant, et aucun repère commun avec le journal du cahier."""
    numero = creer_numero()
    cahier, page = await utiliser_le_cahier(client, entetes(numero=numero))
    texte = json.dumps(gardes())
    assert gardes()
    for secret in (cahier, page.json()["id"], "Awa", "30000", "15000", numero, forme_courte(numero)):
        assert secret not in texte
    colonnes = [c[1] for c in sqlite3.connect(base_cahier).execute("PRAGMA table_info(parcours)")]
    assert colonnes == ["id", "appareil", "etape", "resultat", "minute", "duree_ms"]


async def test_ecrans_signales(client: AsyncClient, gardes: Gardes) -> None:
    """L'heure vient du serveur : l'application dit seulement depuis combien de temps."""
    vus = [{"ecran": "ecran_accueil", "il_y_a_s": 600, "duree_ms": 4000}, {"ecran": "sortie"}]
    reponse = await client.post("/parcours", json={"ecrans": vus}, headers=entetes())
    assert reponse.json() == {"gardes": 2}
    (_, e1, r1, m1, d1), (_, e2, _, m2, d2) = gardes()
    assert (e1, r1, d1, e2, d2, m2 - m1) == ("ecran_accueil", "reussi", 4000, "sortie", None, 10)


@pytest.mark.parametrize("vu", [
    {"ecran": "Awa doit 5000"}, {"ecran": "page_validee"}, {"ecran": "sortie", "note": "Awa"},
    {"ecran": "sortie", "il_y_a_s": -1}, {"ecran": "sortie", "il_y_a_s": 8 * 86400}, {"ecran": "sortie", "duree_ms": 1.5},
])
async def test_ecran_inconnu_refuse(client: AsyncClient, gardes: Gardes, vu: dict[str, Any]) -> None:
    """Ni texte libre, ni étape que seule l'API peut constater, et le refus ne répète rien."""
    reponse = await client.post("/parcours", json={"ecrans": [{"ecran": "sortie"}, vu]}, headers=entetes())
    assert (reponse.status_code, gardes()) == (422, [])
    assert "Awa" not in reponse.text


async def test_changer_d_avis(client: AsyncClient, gardes: Gardes) -> None:
    """Effacer ne touche que son propre appareil, même sans l'en-tête d'accord."""
    un, autre = creer_numero(), creer_numero()
    for numero in (un, autre):
        await client.post("/parcours", json={"ecrans": [{"ecran": "sortie"}]}, headers=entetes(numero=numero))
    assert (await client.delete("/parcours", headers=entetes(None, un))).json() == {"effaces": 1}
    assert len(gardes()) == 1
    assert (await client.delete("/parcours", headers=entetes(None, autre))).json() == {"effaces": 1}


async def test_une_panne_du_suivi_ne_bloque_rien(
    client: AsyncClient, base_cahier: Path, lignes: list[str]
) -> None:
    """Table du suivi détruite : le cahier marche, et la panne se voit dans les journaux."""
    with sqlite3.connect(base_cahier) as connexion:
        connexion.execute("DROP TABLE parcours")
    appareil = entetes()
    await utiliser_le_cahier(client, appareil)
    reponse = await client.post("/parcours", json={"ecrans": [{"ecran": "sortie"}]}, headers=appareil)
    assert (reponse.status_code, reponse.json()) == (200, {"gardes": 0})
    assert any("non notée" in ligne for ligne in lignes)


async def test_vieilles_etapes_effacees(client: AsyncClient, gardes: Gardes) -> None:
    """Au-delà de 90 jours, une simple demande suffit à les effacer, sans accord ni cahier."""
    from parcours.observateur import Observateur

    limite = stockage.minute_actuelle() - 90 * 24 * 60
    stockage.noter([Evenement("a", Ecran.SORTIE, Resultat.REUSSI, m) for m in (limite - 5, limite + 5)])
    assert [e.minute for e in stockage.relire()] == [limite + 5]

    async def rien(*_: Any) -> None:
        """Application qui ne fait rien."""

    await Observateur(rien)({"type": "http", "method": "GET", "headers": []}, rien, rien)  # type: ignore[arg-type]
    assert [ligne[3] for ligne in gardes()] == [limite + 5]


def test_plafond_par_appareil(monkeypatch: pytest.MonkeyPatch) -> None:
    """Un appareil ne peut pas remplir le disque, et n'empêche pas les autres."""
    monkeypatch.setattr(stockage, "PAR_APPAREIL_MAX", 3)
    deux = [Evenement("a", Ecran.SORTIE, Resultat.REUSSI, stockage.minute_actuelle())] * 2
    assert [stockage.noter(deux) for _ in range(3)] == [2, 1, 0]
    assert stockage.noter([Evenement("b", Ecran.SORTIE, Resultat.REUSSI, stockage.minute_actuelle())]) == 1


def test_routes_suivies_existent() -> None:
    """Une route renommée ne doit pas disparaître du suivi sans bruit."""
    from app import app

    declarees = {(m.upper(), route) for route, methodes in app.openapi()["paths"].items() for m in methodes}
    assert set(ROUTES) <= declarees
    assert set(ROUTES.values()) == set(EtapeApi)
    assert not {e.value for e in Ecran} & {e.value for e in EtapeApi}


def test_rapport() -> None:
    """Trois appareils arrêtés à des étapes différentes, dont un encore là."""
    def e(appareil: str, etape: Any, minute: int, resultat: Resultat = Resultat.REUSSI) -> Evenement:
        """@returns une étape"""
        return Evenement(appareil, etape, resultat, minute)

    saisie, validee = EtapeApi.PAGE_SAISIE, EtapeApi.PAGE_VALIDEE
    r = rapport.resumer(
        [
            e("a", saisie, 0), e("a", validee, 2, Resultat.REFUSE), e("a", validee, 32),
            # 31 minutes sans rien : une autre visite
            e("a", saisie, 63), e("b", saisie, 63), e("b", validee, 69), e("c", saisie, 70),
        ],
        100,
    )
    assert (r.appareils, r.visites, r.en_cours) == (3, 4, 1)
    assert [(x.etape, x.appareils, dict(x.resultats)) for x in r.etapes] == [
        (saisie, 3, {Resultat.REUSSI: 4}), (validee, 2, {Resultat.REFUSE: 1, Resultat.REUSSI: 2}),
    ]
    assert dict(r.departs) == {validee: 2, saisie: 1}
    assert [(p.depuis, p.vers, p.fois, p.delai) for p in r.passages] == [(saisie, validee, 2, 4), (validee, validee, 1, 30)]


async def test_rapport_en_ligne_de_commande(client: AsyncClient, capsys: pytest.CaptureFixture[str]) -> None:
    """Le rapport se lit sans désigner aucun appareil, et marche aussi sur une base vide."""
    rapport.main()
    assert "0 appareils" in capsys.readouterr().out
    await utiliser_le_cahier(client, entetes())
    rapport.main()
    sortie = capsys.readouterr().out
    assert "1 appareils, 1 visites, dont 1 en cours" in sortie
    # Le délai peut valoir 1 si la minute change pendant le test
    assert "page_saisie -> page_validee : 1, " in sortie
    assert stockage.relire()[0].appareil not in sortie
