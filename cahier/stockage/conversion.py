"""
Traduit les écritures en JSON et les relit, sans rien perdre.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:12
@ Description: Absent, illisible et zéro restent trois choses différentes

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:41
"""
import datetime as dt
import json
from enum import Enum

from cahier.domaine.coherence import Constat, Raison
from cahier.domaine.journal import Annulation, Ecriture, Inscription
from cahier.domaine.ligne import Champ, Ligne, Manque, NomChamp, Remboursement, Vente
from cahier.domaine.montant import Montant
from cahier.domaine.page import Page
from cahier.domaine.quantite import Quantite
from cahier.domaine.validation import LigneValidee, Signature

type Json = dict[str, Json] | list[Json] | str | int | None

# À augmenter si la forme change. Les anciennes écritures gardent la leur : elles ne se réécrivent pas
VERSION = 1
CHAMPS_REMBOURSEMENT: tuple[NomChamp, ...] = (NomChamp.DATE, NomChamp.CLIENT, NomChamp.MONTANT)
CHAMPS_VENTE = tuple(nom for nom in NomChamp if nom is not NomChamp.MONTANT)


class ContenuIllisible(ValueError):
    """Le texte enregistré n'est pas une écriture de cette version."""


def _objet(valeur: Json) -> dict[str, Json]:
    """@throws ContenuIllisible si la valeur n'est pas un objet"""
    if not isinstance(valeur, dict):
        raise ContenuIllisible("objet attendu")
    return valeur


def _liste(valeur: Json) -> list[Json]:
    """@throws ContenuIllisible si la valeur n'est pas une liste"""
    if not isinstance(valeur, list):
        raise ContenuIllisible("liste attendue")
    return valeur


def _texte(valeur: Json) -> str:
    """@throws ContenuIllisible si la valeur n'est pas un texte"""
    if not isinstance(valeur, str):
        raise ContenuIllisible("texte attendu")
    return valeur


def _entier(valeur: Json) -> int:
    """@throws ContenuIllisible si la valeur n'est pas un entier. Un booléen n'en est pas un"""
    if type(valeur) is not int:
        raise ContenuIllisible("entier attendu")
    return valeur


def _champ(valeur: Champ[dt.date] | Champ[str] | Champ[Montant] | Champ[Quantite]) -> Json:
    """@returns la valeur nue, ou un objet qui dit pourquoi elle manque"""
    match valeur:
        case Manque():
            return {"manque": valeur.value}
        case Montant():
            return valeur.francs
        case Quantite():
            return valeur.milliemes
        case dt.date():
            return valeur.isoformat()
        case _:
            return valeur


def _manque(valeur: Json) -> Manque | None:
    """@returns la raison de l'absence, ou None si une valeur est présente"""
    return Manque(_texte(valeur["manque"])) if isinstance(valeur, dict) else None


def ligne_en_json(ligne: Ligne) -> dict[str, Json]:
    """@returns tous les champs de la ligne, même absents"""
    remboursement = isinstance(ligne, Remboursement)
    noms = CHAMPS_REMBOURSEMENT if remboursement else CHAMPS_VENTE
    type_ = "remboursement" if remboursement else "vente"
    # Seulement s'il y en a : une ligne saisie à la main garde exactement la même forme qu'avant
    lus: dict[str, Json] = {"a_confirmer": [n.value for n in noms if n in ligne.a_confirmer]} if ligne.a_confirmer else {}
    return {"type": type_} | {nom.value: _champ(getattr(ligne, nom.value)) for nom in noms} | lus


def ligne_depuis_json(valeur: Json) -> Ligne:
    """
    @returns la ligne, revérifiée par le domaine
    @throws ContenuIllisible, KeyError ou ValueError si elle n'a pas la forme attendue
    """
    o = _objet(valeur)
    date = _manque(o["date"]) or dt.date.fromisoformat(_texte(o["date"]))
    client = _manque(o["client"]) or _texte(o["client"])
    a_confirmer = frozenset(NomChamp(_texte(nom)) for nom in _liste(o.get("a_confirmer", [])))

    def montant(nom: str) -> Champ[Montant]:
        """@returns le montant de ce champ, ou la raison de son absence"""
        return _manque(o[nom]) or Montant(_entier(o[nom]))

    if o["type"] == "remboursement":
        return Remboursement(date=date, client=client, montant=montant("montant"), a_confirmer=a_confirmer)
    if o["type"] != "vente":
        raise ContenuIllisible("type de ligne inconnu")
    return Vente(
        date=date,
        client=client,
        article=_manque(o["article"]) or _texte(o["article"]),
        quantite=_manque(o["quantite"]) or Quantite(_entier(o["quantite"])),
        prix=montant("prix"),
        total=montant("total"),
        paye=montant("paye"),
        reste=montant("reste"),
        a_confirmer=a_confirmer,
    )


def _signature(signature: Signature) -> Json:
    """@returns l'auteur et l'heure, avec son fuseau"""
    return {"auteur": signature.auteur, "moment": signature.moment.isoformat()}


def _signature_lue(valeur: Json) -> Signature:
    """@returns la signature enregistrée"""
    o = _objet(valeur)
    return Signature(_texte(o["auteur"]), dt.datetime.fromisoformat(_texte(o["moment"])))


def en_texte(ecriture: Ecriture) -> str:
    """
    Écrit une écriture en JSON.

    @returns un texte toujours identique pour la même écriture, donc utilisable pour son empreinte
    """
    contenu: dict[str, Json]
    if isinstance(ecriture, Annulation):
        contenu = {
            "type": "annulation",
            "cible": ecriture.cible,
            "motif": ecriture.motif,
            "signature": _signature(ecriture.signature),
        }
    else:
        validee = ecriture.validee
        constats: list[list[str]] = sorted([c.raison.value, c.champ.value] for c in validee.acceptes)
        contenu = {
            "type": "inscription",
            "remplace": ecriture.remplace,
            "ligne": ligne_en_json(validee.ligne),
            "date_envoi": validee.date_envoi.isoformat(),
            "acceptes": [list(constat) for constat in constats],
            "signature": _signature(validee.signature),
        }
    return json.dumps(contenu | {"v": VERSION}, sort_keys=True, separators=(",", ":"))


def _enum[E: Enum](classe: type[E], valeur: Json) -> E:
    """@returns la valeur de l'énumération qui porte ce texte"""
    return classe(_texte(valeur))


def depuis_texte(numero: int, texte: str) -> Ecriture:
    """
    Relit une écriture.

    @param numero - numéro donné par la base
    @param texte - JSON enregistré
    @returns l'écriture, revérifiée par le domaine
    @throws ContenuIllisible si le texte ne donne pas une écriture valide
    """
    try:
        o = _objet(json.loads(texte))
        if o["v"] != VERSION:
            raise ContenuIllisible("version inconnue")
        if o["type"] == "annulation":
            return Annulation(numero, _entier(o["cible"]), _texte(o["motif"]), _signature_lue(o["signature"]))
        if o["type"] != "inscription":
            raise ContenuIllisible("type d'écriture inconnu")
        validee = LigneValidee(
            ligne_depuis_json(o["ligne"]),
            dt.date.fromisoformat(_texte(o["date_envoi"])),
            frozenset(
                Constat(_enum(Raison, raison), _enum(NomChamp, champ))
                for raison, champ in map(_liste, _liste(o["acceptes"]))
            ),
            _signature_lue(o["signature"]),
        )
        return Inscription(numero, validee, None if o["remplace"] is None else _entier(o["remplace"]))
    # ValueError couvre le JSON abîmé et tous les refus du domaine
    except (KeyError, ValueError) as e:
        raise ContenuIllisible("écriture illisible") from e


def page_en_texte(page: Page) -> str:
    """@returns une page saisie, en JSON"""
    return json.dumps(
        {"v": VERSION, "lignes": [ligne_en_json(ligne) for ligne in page.lignes], "total": _champ(page.total)}
    )


def page_depuis_texte(texte: str) -> Page:
    """
    @returns la page saisie
    @throws ContenuIllisible si le texte ne donne pas une page valide
    """
    try:
        o = _objet(json.loads(texte))
        if o["v"] != VERSION:
            raise ContenuIllisible("version inconnue")
        total = _manque(o["total"]) or Montant(_entier(o["total"]))
        return Page(tuple(ligne_depuis_json(ligne) for ligne in _liste(o["lignes"])), total)
    except (KeyError, ValueError) as e:
        raise ContenuIllisible("page illisible") from e
