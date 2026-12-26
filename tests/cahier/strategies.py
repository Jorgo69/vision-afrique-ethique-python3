"""
Fabrique de lignes de cahier pour les tests par propriétés.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 14:06
@ Description: Lignes cohérentes ou quelconques, champs manquants compris
"""
from datetime import date

from hypothesis import strategies as st

from cahier.domaine.ligne import Manque, Vente
from cahier.domaine.montant import Montant
from cahier.domaine.quantite import Quantite

ENVOI = date(2026, 12, 26)

manques = st.sampled_from(Manque)
# Petites valeurs : les égalités, et donc les cas limites, tombent bien plus souvent
montants = st.integers(min_value=0, max_value=40).map(Montant)
quantites = st.sampled_from([500, 1000, 1500, 2000, 3000, 7000]).map(Quantite)
dates = st.dates(min_value=date(2025, 12, 1), max_value=date(2027, 1, 15))


@st.composite
def ventes_coherentes(draw: st.DrawFn) -> Vente:
    """Vente complète et juste : quantité × prix = total = payé + reste."""
    nombre = draw(st.integers(min_value=1, max_value=1000))
    prix = draw(st.integers(min_value=0, max_value=1_000_000))
    total = nombre * prix
    paye = draw(st.integers(min_value=0, max_value=total))
    return Vente(
        date=ENVOI,
        client="Awa",
        article="riz",
        quantite=Quantite.unites(nombre),
        prix=Montant(prix),
        total=Montant(total),
        paye=Montant(paye),
        reste=Montant(total - paye),
    )


def ventes_quelconques() -> st.SearchStrategy[Vente]:
    """Vente dont chaque champ peut être juste, faux, absent ou illisible."""
    return st.builds(
        Vente,
        date=dates | manques,
        client=st.just("Awa") | manques,
        article=st.just("riz") | manques,
        quantite=quantites | manques,
        prix=montants | manques,
        total=montants | manques,
        paye=montants | manques,
        reste=montants | manques,
    )
