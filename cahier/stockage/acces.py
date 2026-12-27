"""
Crée les cahiers et vérifie qui a le droit de les ouvrir (F-07, D-040).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:19
@ Description: Clé d'accès, code de secours, suppression

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 11:04
"""
import datetime as dt
import hashlib
import hmac
import secrets
from dataclasses import dataclass

from sqlalchemy import Connection, delete, insert, select, update

from cahier.stockage.journal import sceller
from cahier.stockage.tables import acces, cahiers

# Sans I, L, O ni U : ils se confondent avec 1, 0 et V sur un papier écrit à la main
ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
# 20 caractères, soit 100 bits : impossible à deviner, même sans limite d'essais
GROUPES, PAR_GROUPE = 4, 5
_CONFUSIONS = str.maketrans("OIL", "011", "- ")


class AccesRefuse(LookupError):
    """Cahier absent, ou clé qui n'est pas la sienne. Les deux ne se distinguent jamais."""


@dataclass(frozen=True, slots=True)
class Ouverture:
    """Ce qui est montré une seule fois, à la création."""

    cahier_id: str
    # Exclus de l'affichage : une trace ou un journal ne doit pas les contenir
    cle: str
    secours: str

    def __repr__(self) -> str:
        """@returns le cahier seul, sans ses secrets"""
        return f"Ouverture({self.cahier_id})"


def _condensat(secret: str) -> str:
    """@returns de quoi reconnaître un secret sans le garder. Simple, car nos secrets sont tirés au hasard"""
    return hashlib.sha256(secret.encode()).hexdigest()


def _nouvelle_cle() -> str:
    """@returns 32 octets au hasard, écrits en 43 caractères"""
    return secrets.token_urlsafe(32)


def _nouveau_secours() -> str:
    """@returns un code à recopier sur papier, comme 7K2QF-9MWXA-04TBN-HD6PR"""
    return "-".join("".join(secrets.choice(ALPHABET) for _ in range(PAR_GROUPE)) for _ in range(GROUPES))


def _normaliser(code: str) -> str:
    """@returns le code tel qu'il a été créé, malgré les minuscules, espaces, tirets et lettres confondues"""
    return code.upper().translate(_CONFUSIONS)


def creer(connexion: Connection) -> Ouverture:
    """
    Crée un cahier vide.

    @param connexion - transaction d'écriture
    @returns le cahier et ses deux secrets, que rien ne permettra de retrouver ensuite
    """
    ouverture = Ouverture(f"c{secrets.token_urlsafe(16)}", _nouvelle_cle(), _nouveau_secours())
    cahier_id = ouverture.cahier_id
    cree_le = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
    connexion.execute(insert(cahiers).values(id=cahier_id, cree_le=cree_le, sceau=sceller(cahier_id)))
    connexion.execute(
        insert(acces).values(
            cahier_id=cahier_id,
            cle=_condensat(ouverture.cle),
            secours=_condensat(_normaliser(ouverture.secours)),
        )
    )
    return ouverture


def autoriser(connexion: Connection, cahier_id: str, cle: str) -> None:
    """
    Vérifie que la clé ouvre ce cahier. À appeler dans la transaction qui le lit ou l'écrit.

    @throws AccesRefuse si le cahier n'existe pas, ou si la clé n'est pas la sienne
    """
    attendue = connexion.execute(select(acces.c.cle).where(acces.c.cahier_id == cahier_id)).scalar_one_or_none()
    # Comparer même sans cahier : la durée ne dit pas s'il existe
    if not hmac.compare_digest(attendue or "", _condensat(cle)):
        raise AccesRefuse


def changer_cle(connexion: Connection, cahier_id: str) -> str:
    """@returns la nouvelle clé d'un cahier déjà autorisé. L'ancienne ne marche plus"""
    cle = _nouvelle_cle()
    connexion.execute(update(acces).where(acces.c.cahier_id == cahier_id).values(cle=_condensat(cle)))
    return cle


def changer_secours(connexion: Connection, cahier_id: str) -> str:
    """@returns le nouveau code de secours d'un cahier déjà autorisé. L'ancien papier ne marche plus"""
    code = _nouveau_secours()
    connexion.execute(
        update(acces).where(acces.c.cahier_id == cahier_id).values(secours=_condensat(_normaliser(code)))
    )
    return code


def recuperer(connexion: Connection, cahier_id: str, code: str) -> str:
    """
    Donne une nouvelle clé à qui a le code de secours, et bloque l'ancienne.

    Le code reste valable : si la réponse se perd en route, il suffit de recommencer.

    @throws AccesRefuse si le cahier n'existe pas ou si le code n'est pas le sien
    """
    attendu = connexion.execute(
        select(acces.c.secours).where(acces.c.cahier_id == cahier_id)
    ).scalar_one_or_none()
    if not hmac.compare_digest(attendu or "", _condensat(_normaliser(code))):
        raise AccesRefuse
    return changer_cle(connexion, cahier_id)


def retrouver(connexion: Connection, code: str) -> tuple[str, str]:
    """
    Retrouve un cahier avec le seul code de secours : son identifiant est trop long pour un papier.

    Chercher par le condensat ne révèle rien : le code est tiré au hasard, sur 100 bits.

    @returns l'identifiant du cahier et sa nouvelle clé
    @throws AccesRefuse si aucun cahier n'a ce code
    """
    cahier_id = connexion.execute(
        select(acces.c.cahier_id).where(acces.c.secours == _condensat(_normaliser(code)))
    ).scalar_one_or_none()
    if cahier_id is None:
        raise AccesRefuse
    return cahier_id, changer_cle(connexion, cahier_id)


def supprimer(connexion: Connection, cahier_id: str) -> None:
    """Supprime pour toujours un cahier déjà autorisé, avec tout ce qu'il contient."""
    connexion.execute(delete(cahiers).where(cahiers.c.id == cahier_id))
