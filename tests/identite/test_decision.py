"""
Verdict du contrôle d'identité.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 16:11
@ Description: « correspond » exige que tout soit juste
"""
import datetime as dt

import pytest

from identite.decision import Raison, Verdict, Visage, decider
from identite.mrz import Piece, lire_mrz
from tests.identite.test_mrz import CARTE

VALABLE, TROP_TARD = dt.date(2012, 4, 15), dt.date(2012, 4, 16)


@pytest.fixture
def piece() -> Piece:
    """@returns la carte d'exemple, valable jusqu'au 15/04/2012"""
    return lire_mrz(CARTE, VALABLE)


@pytest.mark.parametrize(
    ("lue", "visage", "jour", "verdict", "raisons"),
    [
        (True, Visage.IDENTIQUE, VALABLE, Verdict.CORRESPOND, ()),
        (True, Visage.IDENTIQUE, TROP_TARD, Verdict.A_VERIFIER, (Raison.PIECE_EXPIREE,)),
        (False, Visage.IDENTIQUE, VALABLE, Verdict.A_VERIFIER, (Raison.LIGNES_CODEES_ILLISIBLES,)),
        (True, Visage.ILLISIBLE, VALABLE, Verdict.A_VERIFIER, (Raison.PORTRAIT_ILLISIBLE,)),
        (True, Visage.INCERTAIN, VALABLE, Verdict.A_VERIFIER, (Raison.VISAGE_INCERTAIN,)),
        (False, Visage.ILLISIBLE, VALABLE, Verdict.A_VERIFIER, (Raison.PORTRAIT_ILLISIBLE, Raison.LIGNES_CODEES_ILLISIBLES)),
        (True, Visage.DIFFERENT, VALABLE, Verdict.NE_CORRESPOND_PAS, (Raison.VISAGE_DIFFERENT,)),
        (False, Visage.DIFFERENT, TROP_TARD, Verdict.NE_CORRESPOND_PAS, (Raison.VISAGE_DIFFERENT, Raison.LIGNES_CODEES_ILLISIBLES)),
    ],
)
def test_verdict(piece: Piece, lue: bool, visage: Visage, jour: dt.date, verdict: Verdict, raisons: tuple[Raison, ...]) -> None:
    """Un doute va toujours à un humain, jamais à « correspond »."""
    decision = decider(piece if lue else None, visage, jour)
    assert (decision.verdict, decision.raisons) == (verdict, raisons)
