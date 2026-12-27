"""
Garde les pages saisies tant qu'elles ne sont pas validées.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:22
@ Description: Versions, pour ne jamais valider autre chose que ce qui a été vu

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 10:52
"""
import datetime as dt
import json
import secrets
from dataclasses import dataclass

from sqlalchemy import Connection, delete, func, insert, select, update

from cahier.domaine.page import Page
from cahier.stockage.conversion import page_depuis_texte, page_en_texte
from cahier.stockage.tables import pages

# Un commerçant en retard a quelques pages en attente, pas des centaines
BROUILLONS_MAX = 100


class PageIntrouvable(LookupError):
    """Aucune page de ce cahier n'a cet identifiant."""


class PageChangee(ValueError):
    """La page a changé depuis que le commerçant l'a vue."""


class PageDejaValidee(ValueError):
    """La page est dans les comptes : elle se corrige écriture par écriture."""


class TropDeBrouillons(ValueError):
    """Trop de pages en attente de validation."""


@dataclass(frozen=True, slots=True)
class Brouillon:
    """Page saisie, pas encore dans les comptes."""

    id: str
    version: int
    # Jour du premier envoi : corriger le brouillon le lendemain ne le change pas (F-04)
    date_envoi: dt.date
    page: Page
    # Texte lu sur la photo, à montrer à côté. Vide pour une page saisie à la main
    lu: tuple[str, ...] = ()


def _brouillon(page_id: str, version: int, date_envoi: str, contenu: str | None, lu: str | None) -> Brouillon:
    """@throws PageDejaValidee si la page n'a plus de contenu"""
    if contenu is None:
        raise PageDejaValidee
    return Brouillon(page_id, version, dt.date.fromisoformat(date_envoi), page_depuis_texte(contenu), tuple(json.loads(lu or "[]")))


def creer(connexion: Connection, cahier_id: str, page: Page, date_envoi: dt.date, lu: tuple[str, ...] = ()) -> Brouillon:
    """
    Enregistre une nouvelle page.

    @param lu - texte lu sur la photo, s'il y en a une

    @throws TropDeBrouillons au-delà de BROUILLONS_MAX pages en attente
    """
    en_attente = select(func.count()).where(pages.c.cahier_id == cahier_id, pages.c.contenu.is_not(None))
    if connexion.execute(en_attente).scalar_one() >= BROUILLONS_MAX:
        raise TropDeBrouillons
    brouillon = Brouillon(f"p{secrets.token_urlsafe(12)}", 1, date_envoi, page, lu)
    connexion.execute(
        insert(pages).values(
            id=brouillon.id,
            cahier_id=cahier_id,
            version=1,
            date_envoi=date_envoi.isoformat(),
            contenu=page_en_texte(page),
            lu=json.dumps(lu) if lu else None,
        )
    )
    return brouillon


def lire(connexion: Connection, cahier_id: str, page_id: str) -> Brouillon:
    """
    @returns une page en attente
    @throws PageIntrouvable si elle n'est pas dans ce cahier
    @throws PageDejaValidee si elle est déjà dans les comptes
    """
    ligne = connexion.execute(
        select(pages.c.id, pages.c.version, pages.c.date_envoi, pages.c.contenu, pages.c.lu).where(
            # Le cahier aussi : sinon une page se lirait avec la clé d'un autre cahier (F-07)
            pages.c.id == page_id,
            pages.c.cahier_id == cahier_id,
        )
    ).one_or_none()
    if ligne is None:
        raise PageIntrouvable
    return _brouillon(*ligne)


def lister(connexion: Connection, cahier_id: str) -> list[Brouillon]:
    """@returns les pages en attente, dans l'ordre de leur création"""
    lignes = connexion.execute(
        select(pages.c.id, pages.c.version, pages.c.date_envoi, pages.c.contenu, pages.c.lu)
        .where(pages.c.cahier_id == cahier_id, pages.c.contenu.is_not(None))
        .order_by(pages.c.date_envoi, pages.c.id)
    )
    return [_brouillon(*ligne) for ligne in lignes]


def verifier_version(brouillon: Brouillon, version: int) -> None:
    """@throws PageChangee si le commerçant n'a pas vu cette version"""
    if brouillon.version != version:
        raise PageChangee


def remplacer(connexion: Connection, cahier_id: str, page_id: str, version: int, page: Page) -> Brouillon:
    """
    Remplace le contenu d'une page en attente.

    @param version - version que le commerçant avait sous les yeux
    @returns la page, avec sa nouvelle version
    @throws PageChangee, PageIntrouvable ou PageDejaValidee
    """
    ancien = lire(connexion, cahier_id, page_id)
    verifier_version(ancien, version)
    connexion.execute(
        update(pages).where(pages.c.id == page_id).values(version=version + 1, contenu=page_en_texte(page))
    )
    return Brouillon(page_id, version + 1, ancien.date_envoi, page, ancien.lu)


def marquer_validee(connexion: Connection, page_id: str) -> None:
    """Vide une page entrée dans les comptes, sans l'oublier : la valider deux fois reste impossible."""
    connexion.execute(update(pages).where(pages.c.id == page_id).values(contenu=None, lu=None))


def effacer(connexion: Connection, cahier_id: str, page_id: str) -> None:
    """
    Jette une page en attente. Rien n'était dans les comptes.

    @throws PageIntrouvable ou PageDejaValidee
    """
    lire(connexion, cahier_id, page_id)
    connexion.execute(delete(pages).where(pages.c.id == page_id))
