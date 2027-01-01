"""
Transforme le texte d'une page en lignes à confirmer.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:41
@ Description: Règles fixes, sans IA. Ce qui n'est pas compris est illisible, jamais deviné

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 15:04
"""
import datetime as dt
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from cahier.domaine.ligne import Champ, Ligne, Manque, NomChamp, Remboursement, Vente
from cahier.domaine.montant import Montant, MontantInvalide
from cahier.domaine.page import Page
from cahier.domaine.quantite import Quantite, QuantiteInvalide
from cahier.lecture.dates import lire_date
from cahier.lecture.nombres import (
    Cle,
    Illisible,
    Jeton,
    Mot,
    Nombre,
    decouper,
    lettres_corrigees,
    preparer,
    sans_accent,
)

NOM_MAX = 200
# Au-dessous, un nombre seul est plutôt une quantité qu'une somme en francs
SOMME_MINIMALE = 100
_MOTS_DE_TOTAL = frozenset("page general generale du de la jour journee vente ventes".split())
_SOMMES = (NomChamp.PRIX, NomChamp.TOTAL, NomChamp.PAYE, NomChamp.RESTE, NomChamp.MONTANT)
_CHAMPS = {Cle.PRIX: NomChamp.PRIX, Cle.TOTAL: NomChamp.TOTAL, Cle.PAYE: NomChamp.PAYE, Cle.RESTE: NomChamp.RESTE}


@dataclass(frozen=True, slots=True)
class Lecture:
    """Page proposée, et le texte dont elle vient, à montrer à côté."""

    page: Page
    texte: tuple[str, ...]
    # Lignes où un nombre a été vu, même illisible
    chiffrees: int


def analyser(lignes: Iterable[str], date_envoi: dt.date) -> Lecture:
    """
    Propose une page à partir du texte lu.

    @param lignes - texte lu, de haut en bas
    @param date_envoi - jour de la photo, pour les dates sans année
    @returns la page, dont aucune somme n'est sûre avant l'accord du commerçant (M-14)
    """
    texte: list[str] = []
    resultat: list[Ligne] = []
    total: Champ[Montant] = Manque.ABSENT
    # Une date seule vaut pour toutes les lignes qui suivent
    date: Champ[dt.date] = Manque.ABSENT
    chiffrees = 0

    for brute in lignes:
        # Deux signes sans chiffre : un trait ou une tache, pas une ligne
        if sum(c.isalnum() for c in brute) < 3 and not any(c.isdigit() for c in brute):
            continue
        texte.append(brute.strip())
        ligne = preparer(brute)
        if lue := lire_date(ligne, date_envoi):
            date, ligne = lue
        jetons = decouper(ligne)
        if not jetons:
            continue
        if _est_total(jetons):
            # Deux totaux sur une page : impossible de savoir lequel est le bon
            total = _total(jetons) if total is Manque.ABSENT else Manque.ILLISIBLE
        else:
            chiffrees += any(isinstance(j, Nombre | Illisible) for j in jetons)
            resultat.append(_ligne(jetons, date, lettres_corrigees(brute)))
    return Lecture(Page(tuple(resultat), total), tuple(texte), chiffrees)


def _est_total(jetons: Sequence[Jeton]) -> bool:
    """@returns True pour « Total 45 000 » ou « Total du jour : 45 000 »"""
    return jetons[0] is Cle.TOTAL and all(
        sans_accent(j.texte) in _MOTS_DE_TOTAL for j in jetons if isinstance(j, Mot)
    )


def _total(jetons: Sequence[Jeton]) -> Champ[Montant]:
    """@returns le total de page, s'il n'y a qu'un nombre"""
    valeurs = [j for j in jetons if isinstance(j, Nombre | Illisible)]
    return _montant(valeurs[0]) if len(valeurs) == 1 else Manque.ILLISIBLE


def _montant(jeton: Jeton) -> Champ[Montant]:
    """@returns la somme, ou ILLISIBLE si elle a des centimes ou dépasse le plafond"""
    if not isinstance(jeton, Nombre) or jeton.milliemes % 1000:
        return Manque.ILLISIBLE
    try:
        return Montant(jeton.milliemes // 1000)
    except MontantInvalide:
        return Manque.ILLISIBLE


def _nom(mots: Sequence[Jeton]) -> Champ[str]:
    """@returns les mots réunis, ABSENT s'il n'y en a pas"""
    texte = " ".join(mot.texte for mot in mots if isinstance(mot, Mot))
    if len(texte) > NOM_MAX:
        return Manque.ILLISIBLE
    return texte or Manque.ABSENT


def _ligne(jetons: list[Jeton], date: Champ[dt.date], corrigee: bool) -> Ligne:
    """
    @param corrigee - True si des lettres ont été changées en chiffres (D-030)
    @returns la ligne, chaque somme étant à confirmer
    """
    debut = next((i for i, j in enumerate(jetons) if not isinstance(j, Mot)), len(jetons))
    # « Awa a payé 5 000 » : un nom, un paiement, une somme, et rien d'autre (M-11)
    if debut and [type(j) for j in jetons[debut:]] in ([Cle, Nombre], [Cle, Illisible]) and jetons[debut] is Cle.PAYE:
        mots = jetons[: debut - 1] if sans_accent(getattr(jetons[debut - 1], "texte", "")) == "a" else jetons[:debut]
        client, montant = _nom(mots), _montant(jetons[-1])
        return Remboursement(
            date=date, client=client, montant=montant,
            a_confirmer=_presents({NomChamp.CLIENT: client, NomChamp.MONTANT: montant}),
        )  # fmt: skip
    return _vente(jetons[:debut], jetons[debut:], date, corrigee)


def _presents(champs: dict[NomChamp, Champ[str] | Champ[Montant] | Champ[Quantite]]) -> frozenset[NomChamp]:
    """@returns les champs qui ont une valeur"""
    return frozenset(nom for nom, valeur in champs.items() if not isinstance(valeur, Manque))


def _vente(avant: Sequence[Jeton], suite: list[Jeton], date: Champ[dt.date], corrigee: bool) -> Vente:
    """
    @param avant - mots placés avant le premier nombre
    @param suite - tout le reste
    """
    quantite: Champ[Quantite] = Manque.ABSENT
    apres: list[Jeton] = []
    if _commence_par_quantite(suite):
        quantite = _quantite(suite.pop(0))
        fin = next((i for i, j in enumerate(suite) if not isinstance(j, Mot)), len(suite))
        apres, suite = suite[:fin], suite[fin:]

    # « Awa 3 savon » sépare le nom et l'article. « Awa savon 1 500 » non : ne pas inventer un débiteur
    client, article = (_nom(avant), _nom(apres)) if apres else (Manque.ABSENT, _nom(avant))
    sommes = _sommes(suite)
    a_confirmer = _presents({nom: sommes[nom] for nom in sommes})
    if NomChamp.RESTE in sommes and isinstance(client, str):
        a_confirmer |= {NomChamp.CLIENT}
    if corrigee and isinstance(quantite, Quantite):
        a_confirmer |= {NomChamp.QUANTITE}
    return Vente(
        date=date,
        client=client,
        article=article,
        quantite=quantite,
        prix=sommes.get(NomChamp.PRIX, Manque.ABSENT),
        total=sommes.get(NomChamp.TOTAL, Manque.ABSENT),
        paye=sommes.get(NomChamp.PAYE, Manque.ABSENT),
        reste=sommes.get(NomChamp.RESTE, Manque.ABSENT),
        a_confirmer=a_confirmer,
    )


def _commence_par_quantite(suite: Sequence[Jeton]) -> bool:
    """@returns True si le premier nombre compte des objets, et non des francs"""
    if len(suite) < 2 or not isinstance(suite[0], Nombre | Illisible):
        return False
    petit = isinstance(suite[0], Nombre) and suite[0].milliemes < SOMME_MINIMALE * 1000
    # « 3 savon », « 2 x 15 000 » ou « 2 30 000 »
    return isinstance(suite[1], Mot) or suite[1] is Cle.PRIX or (petit and isinstance(suite[1], Nombre))


def _quantite(jeton: Jeton) -> Champ[Quantite]:
    """@returns la quantité, ou ILLISIBLE si elle est nulle ou démesurée"""
    try:
        return Quantite(jeton.milliemes) if isinstance(jeton, Nombre) else Manque.ILLISIBLE
    except QuantiteInvalide:
        return Manque.ILLISIBLE


def _sommes(suite: Sequence[Jeton]) -> dict[NomChamp, Champ[Montant]]:
    """
    Range les sommes d'une vente dans leurs champs.

    @param suite - ce qui suit l'article
    @returns les champs écrits ; ceux qui manquent n'y sont pas
    """
    sommes: dict[NomChamp, Champ[Montant]] = {}
    libres: list[Champ[Montant]] = []
    incompris = False
    cle: Cle | None = None
    mot_inconnu = False
    for jeton in suite:
        if isinstance(jeton, Cle):
            # « reste » sans somme : quelque chose manque. « payé » seul est normal (M-12)
            incompris |= cle not in (None, Cle.PAYE)
            cle, mot_inconnu = jeton, False
        elif isinstance(jeton, Mot):
            mot_inconnu = True
        elif cle:
            champ = _CHAMPS[cle]
            sommes[champ] = Manque.ILLISIBLE if champ in sommes or mot_inconnu else _montant(jeton)
            cle, mot_inconnu = None, False
        elif mot_inconnu:
            incompris, mot_inconnu = True, False
        elif annonces := [champ for champ in sommes if champ is not NomChamp.PRIX]:
            # « reste 15 0 » : la somme annoncée est coupée, ou suivie d'une autre sans explication
            sommes[annonces[-1]] = Manque.ILLISIBLE
        else:
            libres.append(_montant(jeton))
    incompris |= cle not in (None, Cle.PAYE)

    # Une seule somme : le total. Deux : le prix puis le total
    if NomChamp.TOTAL not in sommes and libres:
        sommes[NomChamp.TOTAL] = libres.pop(1 if len(libres) > 1 and NomChamp.PRIX not in sommes else 0)
    if NomChamp.PRIX not in sommes and libres:
        sommes[NomChamp.PRIX] = libres.pop(0)
    # Rien d'écrit après l'article, ou une somme de trop : le commerçant doit regarder
    if incompris or libres or not sommes:
        vides = [c for c in (NomChamp.TOTAL, NomChamp.RESTE, NomChamp.PAYE) if c not in sommes]
        sommes[vides[0] if vides else NomChamp.TOTAL] = Manque.ILLISIBLE
    return sommes
