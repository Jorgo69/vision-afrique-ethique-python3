"""
Tests des lignes de cahier (règle M-11).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 14:06
@ Description: Construction, champs manquants, lignes non modifiables
"""
from datetime import datetime

import pytest

from cahier.domaine.ligne import LigneInvalide, Manque, Remboursement, Vente
from cahier.domaine.montant import Montant


def test_champ_non_fourni_est_absent() -> None:
    """Un champ non écrit est absent, ni zéro ni illisible."""
    vente = Vente(total=Montant(0))
    assert vente.total == Montant(0)
    assert vente.paye is Manque.ABSENT
    assert Vente(paye=Manque.ILLISIBLE) != Vente()


def test_ligne_non_modifiable() -> None:
    """Une ligne créée ne change plus."""
    vente = Vente(total=Montant(100))
    with pytest.raises(AttributeError):
        vente.total = Montant(200)  # type: ignore[misc]


@pytest.mark.parametrize("texte", ["", "   "])
def test_texte_vide_refuse(texte: str) -> None:
    """Un texte vide doit être déclaré ABSENT : deux façons de dire « rien » seraient un piège."""
    with pytest.raises(LigneInvalide):
        Vente(article=texte)
    with pytest.raises(LigneInvalide):
        Remboursement(client=texte)


def test_date_avec_heure_refusee() -> None:
    """Une date avec heure ne se compare pas à une date simple : refusée dès la création."""
    with pytest.raises(LigneInvalide):
        Vente(date=datetime(2026, 12, 26, 10, 0))
    with pytest.raises(LigneInvalide):
        Remboursement(date=datetime(2026, 12, 26, 10, 0))


def test_texte_piege_conserve_tel_quel() -> None:
    """Un texte hostile reste du texte : il sera neutralisé à l'export (F-05)."""
    piege = "=CMD('x'); DROP TABLE ventes; <script>"
    assert Vente(article=piege).article == piege
