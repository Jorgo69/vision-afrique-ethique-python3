"""
Étapes connues. Aucune autre ne peut être gardée.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:34
@ Description: Liste fermée des étapes et des résultats

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 11:04
"""
from dataclasses import dataclass
from enum import StrEnum


class EtapeApi(StrEnum):
    """Étape que l'API voit elle-même. L'application ne peut pas l'inventer."""

    CAHIER_CREE = "cahier_cree"
    CAHIER_RECUPERE = "cahier_recupere"
    PAGE_SAISIE = "page_saisie"
    PHOTO_LUE = "photo_lue"
    PAGE_MODIFIEE = "page_modifiee"
    PAGE_JETEE = "page_jetee"
    PAGE_VALIDEE = "page_validee"
    ECRITURE_CORRIGEE = "ecriture_corrigee"
    ECRITURE_ANNULEE = "ecriture_annulee"
    DETTES_LUES = "dettes_lues"
    CAHIER_EXPORTE = "cahier_exporte"
    DEFI_DEMANDE = "defi_demande"
    VISAGE_ENREGISTRE = "visage_enregistre"
    VISAGE_VERIFIE = "visage_verifie"


class Ecran(StrEnum):
    """Écran que seule l'application peut signaler."""

    ACCUEIL = "ecran_accueil"
    CREATION = "ecran_creation"
    CODE_SECOURS = "ecran_code_secours"
    SAISIE = "ecran_saisie"
    PHOTO = "ecran_photo"
    CONTROLE = "ecran_controle"
    VALIDATION = "ecran_validation"
    DETTES = "ecran_dettes"
    JOURNAL = "ecran_journal"
    PREUVE_DE_VIE = "ecran_preuve_de_vie"
    CAMERA_REFUSEE = "camera_refusee"
    SORTIE = "sortie"


type Etape = EtapeApi | Ecran


class Resultat(StrEnum):
    """Comment l'étape s'est terminée."""

    REUSSI = "reussi"
    REFUSE = "refuse"
    PANNE = "panne"


@dataclass(frozen=True, slots=True)
class Evenement:
    """Tout ce qui est gardé d'une étape."""

    # Repère propre au suivi : ni le numéro de l'appareil, ni celui des journaux
    appareil: str
    etape: Etape
    resultat: Resultat
    # Minutes depuis 1970 : une heure plus précise aiderait à retrouver la vente dans le cahier
    minute: int
    duree_ms: int | None = None


_CAHIER = "/cahiers/{cahier_id}"
ROUTES: dict[tuple[str, str], EtapeApi] = {
    ("POST", "/cahiers"): EtapeApi.CAHIER_CREE,
    ("POST", "/cahiers/recuperation"): EtapeApi.CAHIER_RECUPERE,
    ("POST", f"{_CAHIER}/recuperation"): EtapeApi.CAHIER_RECUPERE,
    ("POST", f"{_CAHIER}/pages"): EtapeApi.PAGE_SAISIE,
    ("POST", f"{_CAHIER}/photos"): EtapeApi.PHOTO_LUE,
    ("PUT", f"{_CAHIER}/pages/{{page_id}}"): EtapeApi.PAGE_MODIFIEE,
    ("DELETE", f"{_CAHIER}/pages/{{page_id}}"): EtapeApi.PAGE_JETEE,
    ("POST", f"{_CAHIER}/pages/{{page_id}}/validation"): EtapeApi.PAGE_VALIDEE,
    ("POST", f"{_CAHIER}/ecritures/{{numero}}/correction"): EtapeApi.ECRITURE_CORRIGEE,
    ("POST", f"{_CAHIER}/ecritures/{{numero}}/annulation"): EtapeApi.ECRITURE_ANNULEE,
    ("GET", f"{_CAHIER}/dettes"): EtapeApi.DETTES_LUES,
    ("GET", f"{_CAHIER}/export.csv"): EtapeApi.CAHIER_EXPORTE,
    ("POST", "/face/defis"): EtapeApi.DEFI_DEMANDE,
    ("POST", "/face/enregistrer"): EtapeApi.VISAGE_ENREGISTRE,
    ("POST", "/face/verifier"): EtapeApi.VISAGE_VERIFIE,
}


def etape_nommee(nom: str) -> Etape:
    """
    @returns l'étape qui porte ce nom
    @throws ValueError si elle n'est pas dans la liste
    """
    return EtapeApi(nom) if nom in EtapeApi else Ecran(nom)
