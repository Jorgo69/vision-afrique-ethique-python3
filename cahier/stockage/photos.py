"""
Reconnaît une photo déjà envoyée (F-01).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:52
@ Description: Par l'empreinte du fichier, dans le même cahier
"""
from sqlalchemy import Connection, insert, select

from cahier.stockage.tables import photos


class PhotoDejaEnvoyee(ValueError):
    """Ce fichier a déjà donné une page."""

    def __init__(self, page_id: str) -> None:
        """@param page_id - page qu'il a donnée, à montrer au commerçant"""
        super().__init__("photo déjà envoyée")
        self.page_id = page_id


def refuser_si_connue(connexion: Connection, cahier_id: str, empreinte: str) -> None:
    """
    @param empreinte - SHA-256 du fichier reçu
    @throws PhotoDejaEnvoyee si ce cahier l'a déjà reçu, sauf si la page a été jetée depuis
    """
    page_id = connexion.scalar(
        select(photos.c.page_id).where(photos.c.cahier_id == cahier_id, photos.c.empreinte == empreinte)
    )
    if page_id is not None:
        raise PhotoDejaEnvoyee(page_id)


def noter(connexion: Connection, cahier_id: str, empreinte: str, page_id: str) -> None:
    """
    Retient la photo d'une page qui vient d'être créée.

    @throws PhotoDejaEnvoyee si elle est arrivée deux fois en même temps
    """
    refuser_si_connue(connexion, cahier_id, empreinte)
    connexion.execute(insert(photos).values(cahier_id=cahier_id, empreinte=empreinte, page_id=page_id))
