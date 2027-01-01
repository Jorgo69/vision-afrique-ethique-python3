"""
Installation selon la machine, et lecture précise en arrière-plan (D-066).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 16:57
@ Description: Sans réseau ni vrai modèle
"""
import asyncio
import hashlib
import io
import tarfile
import threading
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient
from PIL import Image

from cahier.lecture.attente import LECTURES
from core.errors import ErrorCode
from services import choix_lecture, installer, modeles
from services.choix_lecture import Lecture, lecture_choisie, moteur_precis, verifier_lecture
from services.controle_image import ImageRefusee
from services.installer import Machine, conseil, main, obstacles
from services.modeles import Fichier, ModeleRefuse
from tests.outils_cahier import Cahier, erreur
from tests.test_photo_cahier import TEXTE, envoyer, photo

PETITE, GRANDE = Machine(1_900, 2, 20_000), Machine(3_800, 2, 20_000)


def _archive() -> bytes:
    """@returns une archive de la même forme que celle de llama.cpp"""
    sortie = io.BytesIO()
    with tarfile.open(fileobj=sortie, mode="w:gz") as contenu:
        info = tarfile.TarInfo("llama-b13880/llama-server")
        info.size = 4
        contenu.addfile(info, io.BytesIO(b"prog"))
    return sortie.getvalue()


@pytest.fixture
def reseau(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Remplace les vrais fichiers par des petits. @returns les adresses téléchargées"""
    appels: list[str] = []
    contenus = {"https://x/archive": _archive()}

    def faux(nom: str, adresse: str) -> Fichier:
        """@returns un fichier dont l'empreinte est juste"""
        return Fichier(nom, adresse, hashlib.sha256(contenus.setdefault(adresse, nom.encode())).hexdigest())

    monkeypatch.setattr(modeles, "DOSSIER", tmp_path / "modeles")
    monkeypatch.setattr(modeles, "_ouvrir", lambda url: appels.append(url) or io.BytesIO(contenus[url]))
    monkeypatch.setattr(installer, "VISAGE", (faux("visage", "https://x/visage"),))
    monkeypatch.setattr(choix_lecture, "LECTURE_LEGERE", (faux("leger", "https://x/leger"),))
    monkeypatch.setattr(choix_lecture, "MODELE_PRECIS", faux("precis/m", "https://x/m"))
    monkeypatch.setattr(choix_lecture, "VISION_PRECISE", faux("precis/v", "https://x/v"))
    monkeypatch.setattr(choix_lecture, "LLAMA", faux("precis/a.tar.gz", "https://x/archive"))
    monkeypatch.setattr(choix_lecture, "precis_possible", lambda: True)
    monkeypatch.setattr(installer, "precis_possible", lambda: True)
    monkeypatch.setattr(installer, "machine", lambda: GRANDE)
    return appels


def test_conseil_selon_la_machine(reseau: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    """2 Go : léger. 4 Go : précis. Sans programme pour ce système : léger."""
    assert (conseil(PETITE), conseil(GRANDE)) == (Lecture.LEGER, Lecture.PRECIS)
    assert obstacles(Lecture.LEGER, PETITE) == []
    assert len(obstacles(Lecture.PRECIS, Machine(1_900, 2, 10))) == 2
    monkeypatch.setattr(installer, "precis_possible", lambda: False)
    assert conseil(GRANDE) is Lecture.LEGER


def test_limites_de_docker(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """La limite du conteneur compte, pas la mémoire du PC."""
    monkeypatch.setattr(installer, "_CGROUP", tmp_path)
    monkeypatch.setattr(modeles, "DOSSIER", tmp_path)
    (tmp_path / "memory.max").write_text("536870912\n")
    (tmp_path / "cpu.max").write_text("100000 100000\n")
    assert (installer.machine().memoire_mo, installer.machine().processeurs) == (512, 1)
    (tmp_path / "memory.max").write_text("max\n")
    (tmp_path / "cpu.max").write_text("max 100000\n")
    assert installer.machine().memoire_mo > 512


def test_installer_puis_changer(reseau: list[str]) -> None:
    """Un changement ne télécharge que ce qui manque, et le retour en arrière est immédiat."""
    assert lecture_choisie() is Lecture.LEGER
    assert main(["--liste"]) == 0
    assert reseau == []
    assert main(["--lecture", "leger"]) == 0
    assert reseau == ["https://x/visage", "https://x/leger"]
    assert main(["--lecture", "precis"]) == 0
    assert verifier_lecture() is Lecture.PRECIS
    assert moteur_precis().read_bytes() == b"prog"
    assert len(reseau) == 5
    # Relancée sans personne au clavier, comme à une mise à jour : le choix ne bouge pas
    assert main([]) == 0
    assert (lecture_choisie(), len(reseau)) == (Lecture.PRECIS, 5)
    assert main(["--lecture", "leger"]) == 0
    assert (verifier_lecture(), len(reseau)) == (Lecture.LEGER, 5)


def test_question(reseau: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    """Une faute de frappe redemande. Entrée prend le conseil."""
    reponses = iter(["lourd", ""])
    monkeypatch.setattr("builtins.input", lambda _: next(reponses))
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)
    assert main([]) == 0
    assert lecture_choisie() is Lecture.PRECIS


def test_installation_refusee(reseau: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    """Machine trop petite, ou fichier modifié : l'ancien choix reste."""
    monkeypatch.setattr(installer, "machine", lambda: PETITE)
    assert main(["--lecture", "precis"]) == 1
    assert reseau == []
    monkeypatch.setattr(modeles, "_ouvrir", lambda url: io.BytesIO(b"pirate"))
    assert main(["--lecture", "precis", "--forcer"]) == 1
    assert lecture_choisie() is Lecture.LEGER


def test_demarrage_refuse(reseau: list[str]) -> None:
    """Modèle précis abîmé ou choix illisible : dit au démarrage."""
    main(["--lecture", "precis"])
    moteur_precis().unlink()
    with pytest.raises(ModeleRefuse, match="llama"):
        verifier_lecture()
    main(["--lecture", "precis"])
    (modeles.DOSSIER / "precis" / "m").write_bytes(b"pirate")
    with pytest.raises(ModeleRefuse):
        verifier_lecture()
    (modeles.DOSSIER / "lecture.txt").write_text("autre")
    with pytest.raises(ModeleRefuse):
        verifier_lecture()


# --- Lecture en arrière-plan ---


@pytest.fixture
def precis(monkeypatch: pytest.MonkeyPatch) -> Iterator[Callable[..., threading.Event]]:
    """@returns de quoi choisir ce que le modèle précis lira. La lecture attend l'évènement rendu"""
    monkeypatch.setattr("api.endpoints.photos.lecture_choisie", lambda: Lecture.PRECIS)
    ouverts: list[threading.Event] = []

    def choisir(*lignes: str, panne: Exception | None = None) -> threading.Event:
        """Installe un faux modèle."""
        suite = threading.Event()
        ouverts.append(suite)

        def lire(image: Image.Image) -> list[str]:
            """Attend, puis lit ou échoue."""
            assert suite.wait(10)
            if panne:
                raise panne
            return list(lignes)

        monkeypatch.setattr("cahier.lecture.photo.lire_precisement", lire)
        return suite

    yield choisir
    for suite in ouverts:
        suite.set()
    LECTURES.arreter()


async def fin(cahier: Cahier, lecture: str) -> dict[str, Any]:
    """@returns la lecture, une fois finie"""
    for _ in range(200):
        corps: dict[str, Any] = (await cahier.lire(f"/lectures/{lecture}")).json()
        if corps["etat"] in ("terminee", "echouee"):
            return corps
        await asyncio.sleep(0.02)
    raise AssertionError("lecture sans fin")


async def test_lecture_en_arriere_plan(cahier: Cahier, client: AsyncClient, precis: Callable[..., threading.Event], base_cahier: Path) -> None:
    """202 tout de suite, puis la page. Renvoyer la même photo ne la relit pas."""
    suite = precis(*TEXTE)
    reponse = await envoyer(cahier, photo(), cle="precise-01")
    lecture = reponse.json()["lecture"]
    assert (reponse.status_code, reponse.headers["cache-control"]) == (202, "no-store")
    assert (await cahier.lire("/pages")).json() == {"pages": []}
    assert (await envoyer(cahier, photo(), cle="precise-01")).json()["lecture"] == lecture
    # Une autre photo du même cahier attend son tour chez le commerçant
    assert erreur(await envoyer(cahier, photo(9))) == (503, "SERVER_BUSY")
    assert photo()[8:60] not in b"".join(f.read_bytes() for f in base_cahier.parent.iterdir())
    suite.set()
    finie = await fin(cahier, lecture)
    assert (finie["etat"], finie["erreur"]) == ("terminee", None)
    page = (await cahier.lire(f"/pages/{finie['page']}")).json()
    assert (page["total"], page["lu"], len(page["lignes"])) == (51000, TEXTE, 3)
    assert erreur(await envoyer(cahier, photo())) == (409, "PHOTO_ALREADY_SENT")


async def test_lecture_d_un_autre(cahier: Cahier, client: AsyncClient, precis: Callable[..., threading.Event]) -> None:
    """Ni sans clé, ni depuis un autre cahier."""
    precis(*TEXTE)
    lecture = (await envoyer(cahier, photo())).json()["lecture"]
    autre = (await client.post("/cahiers")).json()
    assert erreur(await Cahier(client, autre["id"], autre["cle"]).lire(f"/lectures/{lecture}")) == (404, "READING_NOT_FOUND")
    assert erreur(await Cahier(client, cahier.id, "x" * 43).lire(f"/lectures/{lecture}")) == (404, "NOTEBOOK_NOT_FOUND")
    assert (await client.get(f"/cahiers/{cahier.id}/lectures/{lecture}")).status_code == 401


@pytest.mark.parametrize(
    ("lues", "panne", "code"),
    [
        ((), ImageRefusee(ErrorCode.READING_FAILED), "READING_FAILED"),
        ((), RuntimeError("Awa Secrete"), "READING_FAILED"),
        (("Les animaux", "de la ferme", "mangent"), None, "NOT_A_SALES_PAGE"),
    ],
)
async def test_lecture_echouee(
    cahier: Cahier, precis: Callable[..., threading.Event], lignes: list[str], lues: tuple[str, ...], panne: Exception | None, code: str
) -> None:
    """Une raison claire, aucune page, et la photo peut être renvoyée."""
    precis(*lues, panne=panne).set()
    finie = await fin(cahier, (await envoyer(cahier, photo())).json()["lecture"])
    assert (finie["etat"], finie["page"], finie["erreur"]["code"]) == ("echouee", None, code)
    assert (await cahier.lire("/pages")).json() == {"pages": []}
    assert not any("Secrete" in ligne for ligne in lignes)
    precis(*TEXTE).set()
    assert (await fin(cahier, (await envoyer(cahier, photo())).json()["lecture"]))["etat"] == "terminee"


async def test_file_pleine(client: AsyncClient, base_cahier: Path, precis: Callable[..., threading.Event]) -> None:
    """Cinq lectures au plus attendent, tous cahiers confondus."""
    precis(*TEXTE)
    statuts = []
    for _ in range(6):
        cree = (await client.post("/cahiers")).json()
        statuts.append((await envoyer(Cahier(client, cree["id"], cree["cle"]), photo())).status_code)
    assert statuts == [202] * 5 + [503]
