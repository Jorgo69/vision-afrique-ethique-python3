"""
Défi de la preuve de vie : ordres, signature, durée, usage unique (T-14).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 09:53
@ Description: Falsifications, expiration, rejeu et demandes simultanées
"""
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import pairwise

import pytest
from hypothesis import given
from hypothesis import strategies as st

from core.errors import ErrorCode
from services import defi
from services.defi import DUREE, DefiRefuse, creer_defi, utiliser_defi
from services.pose import Sens


@pytest.fixture(autouse=True)
def liste_neuve(monkeypatch: pytest.MonkeyPatch) -> None:
    """Chaque test part d'une liste vide de défis utilisés."""
    monkeypatch.setattr(defi, "_UTILISES", defi.DefisUtilises())


def refus(texte: str) -> ErrorCode:
    """@returns la raison du refus d'un défi"""
    with pytest.raises(DefiRefuse) as erreur:
        utiliser_defi(texte)
    return erreur.value.code


def test_ordres_utiles_et_varies() -> None:
    """De face d'abord, jamais deux fois de suite le même, les deux côtés toujours demandés."""
    tirages = Counter(tuple(creer_defi().ordres) for _ in range(600))
    for ordres in tirages:
        assert len(ordres) == 4
        assert ordres[0] is Sens.FACE
        assert all(un is not suivant for un, suivant in pairwise(ordres))
        # Sans cela, deux photos suffiraient : une de face et une d'un seul côté
        assert {Sens.GAUCHE, Sens.DROITE} <= set(ordres)
    # Les 6 suites possibles sortent toutes, sans favorite
    assert len(tirages) == 6
    assert min(tirages.values()) > 50


def test_defi_accepte_une_seule_fois() -> None:
    """Le défi rend les ordres donnés, puis ne sert plus."""
    cree = creer_defi()
    assert utiliser_defi(cree.texte) == cree.ordres
    assert refus(cree.texte) is ErrorCode.CHALLENGE_ALREADY_USED


class EnsembleLent(set[str]):
    """Laisse le temps à une autre demande d'arriver entre la vérification et l'ajout."""

    def __contains__(self, numero: object) -> bool:
        """Répond, puis attend un peu."""
        present = super().__contains__(numero)
        time.sleep(0.005)
        return present


def test_demandes_simultanees(monkeypatch: pytest.MonkeyPatch) -> None:
    """Vingt demandes en même temps avec le même défi : une seule passe."""
    monkeypatch.setattr(defi._UTILISES, "_numeros", EnsembleLent())
    texte = creer_defi().texte

    def essayer(_: int) -> bool:
        """@returns True si le défi est accepté"""
        try:
            utiliser_defi(texte)
        except DefiRefuse:
            return False
        return True

    with ThreadPoolExecutor(20) as fils:
        assert sum(fils.map(essayer, range(20))) == 1


def test_expiration(monkeypatch: pytest.MonkeyPatch) -> None:
    """Accepté juste avant la fin, refusé une fois le délai passé."""
    debut = 1_800_000_000.0
    monkeypatch.setattr(defi, "_maintenant", lambda: debut)
    un, autre = creer_defi(), creer_defi()
    monkeypatch.setattr(defi, "_maintenant", lambda: debut + DUREE - 1)
    assert utiliser_defi(un.texte) == un.ordres
    monkeypatch.setattr(defi, "_maintenant", lambda: debut + DUREE + 1)
    assert refus(autre.texte) is ErrorCode.CHALLENGE_EXPIRED
    # Un défi déjà utilisé reste refusé après sa fin
    assert refus(un.texte) is ErrorCode.CHALLENGE_EXPIRED


def test_chaque_caractere_est_protege() -> None:
    """Changer un seul caractère, où que ce soit, rend le défi invalide."""
    texte = creer_defi().texte
    for i, lettre in enumerate(texte):
        faux = texte[:i] + ("0" if lettre != "0" else "1") + texte[i + 1 :]
        assert refus(faux) is ErrorCode.INVALID_CHALLENGE, i
    for faux in (texte + "a", texte + "\n", " " + texte):
        assert refus(faux) is ErrorCode.INVALID_CHALLENGE
    # Le défi intact n'a pas été consommé par ces essais
    assert utiliser_defi(texte)


@given(st.text(max_size=200))
def test_texte_quelconque_refuse(texte: str) -> None:
    """Aucun texte reçu ne provoque une panne."""
    assert refus(texte) is ErrorCode.INVALID_CHALLENGE


def test_defi_d_un_autre_demarrage_refuse(monkeypatch: pytest.MonkeyPatch) -> None:
    """Après un redémarrage la liste des défis utilisés est vide : les anciens ne doivent plus servir."""
    texte = creer_defi().texte
    utiliser_defi(texte)
    monkeypatch.setattr(defi, "_CLE", b"autre demarrage")
    monkeypatch.setattr(defi, "_UTILISES", defi.DefisUtilises())
    assert refus(texte) is ErrorCode.INVALID_CHALLENGE


def test_liste_bornee_et_videe() -> None:
    """La liste refuse au lieu de grossir ou d'oublier, puis se vide quand les défis expirent."""
    liste = defi.DefisUtilises(maximum=2)
    assert liste.ajouter("a", fin=100, maintenant=10)
    assert liste.ajouter("b", fin=101, maintenant=10)
    with pytest.raises(DefiRefuse) as erreur:
        liste.ajouter("c", fin=102, maintenant=10)
    assert erreur.value.code is ErrorCode.SERVER_BUSY
    # Pleine, elle reconnaît encore un rejeu
    assert not liste.ajouter("a", fin=100, maintenant=10)
    # « a » a expiré : une place se libère
    assert liste.ajouter("c", fin=102, maintenant=100.5)
    assert len(liste) == 2
