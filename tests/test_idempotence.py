"""
Une demande renvoyée ne compte jamais deux fois (T-05).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:19
@ Description: Coupures, envois simultanés, clé réutilisée, durée de conservation
"""
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import func, select

from cahier.stockage import acces, base, idempotence
from cahier.stockage.base import ecrire, lire
from cahier.stockage.idempotence import DUREE, CleReutilisee, Reponse, une_fois
from cahier.stockage.tables import reponses

pytestmark = pytest.mark.usefixtures("base_cahier")


class Compteur:
    """Action qui compte ses exécutions."""

    def __init__(self) -> None:
        """Rien de fait."""
        self.fois = 0

    def __call__(self) -> Reponse:
        """@returns une réponse différente à chaque exécution"""
        self.fois += 1
        return Reponse(201, f'{{"fois":{self.fois}}}')


@pytest.fixture
def cahier() -> str:
    """@returns un cahier neuf"""
    with ecrire() as connexion:
        return acces.creer(connexion).cahier_id


def envoyer(cahier: str, cle: str, demande: bytes, action: Compteur) -> tuple[Reponse, bool]:
    """Joue une demande dans sa propre transaction."""
    with ecrire() as connexion:
        return une_fois(connexion, cahier, cle, demande, action)


def test_renvoi_apres_redemarrage(cahier: str) -> None:
    """Même réponse, une seule action, même si l'API a redémarré entre-temps."""
    action = Compteur()
    premiere = envoyer(cahier, "cle-numero-1", b"vente", action)
    for moteur in base._moteurs.values():
        moteur.dispose()
    assert premiere == (Reponse(201, '{"fois":1}'), False)
    assert envoyer(cahier, "cle-numero-1", b"vente", action) == (premiere[0], True)
    # Une vraie deuxième vente a sa propre clé
    assert envoyer(cahier, "cle-numero-2", b"vente", action)[0].corps == '{"fois":2}'


def test_vingt_envois_simultanes(cahier: str) -> None:
    """Un seul fait l'action, les autres attendent et reçoivent sa réponse."""
    action = Compteur()
    with ThreadPoolExecutor(20) as fils:
        recues = list(fils.map(lambda _: envoyer(cahier, "cle-numero-1", b"vente", action), range(20)))
    assert action.fois == 1
    assert {r.corps for r, _ in recues} == {'{"fois":1}'}
    assert sum(deja for _, deja in recues) == 19


def test_cle_reutilisee(cahier: str) -> None:
    """Même clé, autre contenu : refus, sans action."""
    action = Compteur()
    envoyer(cahier, "cle-numero-1", b"vente de 100", action)
    with pytest.raises(CleReutilisee):
        envoyer(cahier, "cle-numero-1", b"vente de 900", action)
    assert action.fois == 1


def test_cle_propre_a_chaque_cahier(cahier: str) -> None:
    """Deux commerçants peuvent tirer la même clé sans se gêner ni se voir."""
    action = Compteur()
    with ecrire() as connexion:
        autre = acces.creer(connexion).cahier_id
    assert envoyer(cahier, "cle-numero-1", b"a", action)[0].corps == '{"fois":1}'
    assert envoyer(autre, "cle-numero-1", b"b", action)[0].corps == '{"fois":2}'


def test_action_refusee_ne_laisse_rien(cahier: str) -> None:
    """Après un refus ou une coupure, la même clé peut resservir."""

    def refuser() -> Reponse:
        """Échoue avant de répondre."""
        raise ZeroDivisionError

    with pytest.raises(ZeroDivisionError), ecrire() as connexion:
        une_fois(connexion, cahier, "cle-numero-1", b"vente", refuser)
    action = Compteur()
    assert envoyer(cahier, "cle-numero-1", b"corrigee", action) == (Reponse(201, '{"fois":1}'), False)


def test_oubli_apres_trente_jours(cahier: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Gardée jusqu'au bout des 30 jours, puis effacée de la base."""
    action = Compteur()
    monkeypatch.setattr(idempotence, "_maintenant", lambda: 1_000_000)
    envoyer(cahier, "cle-numero-1", b"vente", action)
    monkeypatch.setattr(idempotence, "_maintenant", lambda: 1_000_000 + DUREE)
    assert envoyer(cahier, "cle-numero-1", b"vente", action)[1]
    monkeypatch.setattr(idempotence, "_maintenant", lambda: 1_000_000 + DUREE + 1)
    envoyer(cahier, "cle-numero-2", b"autre", action)
    with lire() as connexion:
        assert connexion.execute(select(func.count()).select_from(reponses)).scalar_one() == 1


def test_supprimees_avec_le_cahier(cahier: str) -> None:
    """Les réponses contiennent des noms : elles partent avec le cahier."""
    envoyer(cahier, "cle-numero-1", b"vente", Compteur())
    with ecrire() as connexion:
        acces.supprimer(connexion, cahier)
    with lire() as connexion:
        assert connexion.execute(select(func.count()).select_from(reponses)).scalar_one() == 0
