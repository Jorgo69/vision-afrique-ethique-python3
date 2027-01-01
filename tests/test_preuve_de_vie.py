"""
Enregistrer et vérifier avec preuve de vie (T-14 phase 2).

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 09:58
@ Description: Règles et contrat HTTP, avec un modèle simulé, puis attaques avec le vrai modèle

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 21:31
"""
from collections.abc import Callable
from typing import Any

import cv2
import numpy as np
import pytest
from httpx import AsyncClient, Response

from bancs.visage.pose import photo_plate
from core.errors import ErrorCode
from services import defi
from services.controle_image import ImageRefusee
from services.face_extractor import Analyse, Visage
from services.pose import Sens
from tests.conftest import FauxModele
from tests.test_pose import tete

# Angle de tête pour chaque ordre
ANGLES = {"face": 0, "gauche": 40, "droite": -40}


def direction(numero: int) -> np.ndarray:
    """@returns l'empreinte d'une personne : deux personnes n'ont aucune ressemblance"""
    return np.eye(128, dtype=np.float32)[numero]


class ModeleDeTetes(FauxModele):
    """
    Lit dans la couleur de la photo ce qu'il doit répondre.

    Bleu : angle de la tête + 100. Vert : numéro de la personne. Rouge : nombre de visages.
    """

    def detecter(self, image: Any) -> list[Visage]:
        """Rend autant de visages que demandé, tournés comme demandé."""
        angle, _, nombre = image[0, 0]
        return [Visage(120, tete(float(angle) - 100))] * int(nombre)

    def redresser(self, image: Any, visage: Visage) -> Any:
        """Glisse le numéro de la personne dans un coin, que le contrôle de netteté ne lit pas."""
        redresse = self.redresse.copy()
        redresse[0, 0] = image[0, 0]
        return redresse

    def empreinte(self, redresse: Any) -> Any:
        """Rend l'empreinte de la personne écrite dans le coin."""
        self.empreintes += 1
        return direction(int(redresse[0, 0, 1]))


def photo(angle: int, personne: int = 1, visages: int = 1) -> bytes:
    """@returns une image unie que ModeleDeTetes sait lire"""
    image = np.full((220, 220, 3), (angle + 100, personne, visages), np.uint8)
    return cv2.imencode(".png", image)[1].tobytes()


@pytest.fixture
def modele(monkeypatch: pytest.MonkeyPatch) -> ModeleDeTetes:
    """Remplace les vrais modèles, et repart d'une liste de défis vide."""
    faux = ModeleDeTetes()
    monkeypatch.setattr("services.face_extractor._get_model", lambda: faux)
    monkeypatch.setattr(defi, "_UTILISES", defi.DefisUtilises())
    return faux


async def demander(client: AsyncClient) -> tuple[str, list[str]]:
    """@returns un défi neuf et ses mouvements"""
    reponse = await client.post("/face/defis")
    assert reponse.status_code == 201
    assert reponse.headers["cache-control"] == "no-store"
    corps = reponse.json()
    assert corps["expires_in"] == 90
    return corps["challenge"], corps["moves"]


async def envoyer(client: AsyncClient, route: str, challenge: str, photos: list[bytes], **champs: str) -> Response:
    """Envoie les photos d'un défi."""
    return await client.post(
        f"/face/{route}",
        files=[("photos", (f"{i}.png", p, "image/png")) for i, p in enumerate(photos)],
        data={"challenge": challenge, **champs},
    )


def erreur(reponse: Response) -> tuple[int, str, int | None]:
    """@returns le statut, le code et le numéro de la photo en cause"""
    detail = reponse.json()["detail"]["error"]
    assert detail["message"] and detail["details"]
    return reponse.status_code, detail["code"], detail.get("photo")


async def reussir(client: AsyncClient, personne: int = 1) -> str:
    """@returns le token d'une personne qui suit le défi"""
    challenge, ordres = await demander(client)
    reponse = await envoyer(client, "enregistrer", challenge, [photo(ANGLES[o], personne) for o in ordres])
    assert reponse.status_code == 200, reponse.text
    return str(reponse.json()["token"])


async def test_enregistrer_puis_verifier(client: AsyncClient, modele: ModeleDeTetes) -> None:
    """La même personne est reconnue, une autre ne l'est pas, sans jamais donner de score."""
    token = await reussir(client)
    for personne, attendu in ((1, True), (2, False)):
        challenge, ordres = await demander(client)
        photos = [photo(ANGLES[o], personne) for o in ordres]
        reponse = await envoyer(client, "verifier", challenge, photos, token_reference=token)
        assert reponse.status_code == 200
        assert reponse.json()["match_found"] is attendu
        assert set(reponse.json()) == {"status", "match_found", "detail"}
        assert not any(lettre.isdigit() for lettre in reponse.json()["detail"])


async def test_token_utilisable_avec_match(client: AsyncClient, modele: ModeleDeTetes) -> None:
    """Le token d'un enregistrement avec preuve de vie sert aussi à /face/match."""
    token = await reussir(client)
    reponse = await client.post(
        "/face/match", files={"image": ("p.png", photo(0), "image/png")}, data={"token_reference": token}
    )
    assert reponse.json()["match_found"] is True


@pytest.mark.parametrize("route", ["enregistrer", "verifier"])
@pytest.mark.parametrize(
    ("changer", "attendu"),
    [
        # Même photo quatre fois : le deuxième mouvement manque toujours
        (lambda ordres: [photo(0)] * 4, ("WRONG_HEAD_POSITION", 2)),
        (lambda ordres: [photo(-ANGLES[o]) for o in ordres], ("WRONG_HEAD_POSITION", 2)),
        # Tête à moitié tournée : pas assez nette pour décider
        (lambda ordres: [photo(20)] + [photo(ANGLES[o]) for o in ordres[1:]], ("WRONG_HEAD_POSITION", 1)),
        # Une autre personne sur une seule des photos, à chaque place
        (lambda ordres: [photo(ANGLES[o], 2 if i == 0 else 1) for i, o in enumerate(ordres)], ("DIFFERENT_PEOPLE", None)),
        (lambda ordres: [photo(ANGLES[o], 2 if i == 3 else 1) for i, o in enumerate(ordres)], ("DIFFERENT_PEOPLE", None)),
        (lambda ordres: [photo(ANGLES[o], visages=1 + (i == 2)) for i, o in enumerate(ordres)], ("MULTIPLE_FACES", 3)),
        (lambda ordres: [photo(ANGLES[o], visages=int(i != 3)) for i, o in enumerate(ordres)], ("NO_FACE_DETECTED", 4)),
    ],
)
async def test_photos_refusees(
    client: AsyncClient,
    modele: ModeleDeTetes,
    route: str,
    changer: Callable[[list[str]], list[bytes]],
    attendu: tuple[str, int | None],
) -> None:
    """Chaque refus dit pourquoi, et quelle photo est en cause."""
    token = await reussir(client)
    challenge, ordres = await demander(client)
    reponse = await envoyer(client, route, challenge, changer(ordres), token_reference=token)
    assert erreur(reponse) == (400, *attendu)
    # Un échec use le défi : impossible d'essayer des photos jusqu'à ce que ça passe
    reponse = await envoyer(client, route, challenge, [photo(ANGLES[o]) for o in ordres], token_reference=token)
    assert erreur(reponse) == (400, "CHALLENGE_ALREADY_USED", None)


async def test_verifier_compare_toutes_les_photos(
    client: AsyncClient, modele: ModeleDeTetes, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Une personne à mi-chemin entre deux visages ne passe pas grâce à sa seule photo de face."""
    token = await reussir(client)
    # Personne 3 : ressemble à moitié à 1 et à 2, donc aux deux au-dessus du seuil
    melange = (direction(1) + direction(2)) / np.sqrt(2)
    vrai = ModeleDeTetes.empreinte
    monkeypatch.setattr(
        ModeleDeTetes, "empreinte", lambda soi, r: melange if r[0, 0, 1] == 3 else vrai(soi, r)
    )
    challenge, ordres = await demander(client)
    # De face, le mélange. Tournée, la personne 2 seule, qui ne ressemble pas au token
    photos = [photo(ANGLES[o], 3 if o == "face" else 2) for o in ordres]
    reponse = await envoyer(client, "verifier", challenge, photos, token_reference=token)
    assert (reponse.status_code, reponse.json().get("match_found")) == (200, False)


async def test_glissement_d_une_personne_a_l_autre(
    client: AsyncClient, modele: ModeleDeTetes, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Chaque photo ressemble à la précédente, mais la dernière ne ressemble plus à la première."""
    angles = np.radians([0, 50, 50, 100])
    monkeypatch.setattr(
        ModeleDeTetes,
        "empreinte",
        lambda soi, r: np.cos(angles[r[0, 0, 1]]) * direction(0) + np.sin(angles[r[0, 0, 1]]) * direction(1),
    )
    challenge, ordres = await demander(client)
    reponse = await envoyer(client, "enregistrer", challenge, [photo(ANGLES[o], i) for i, o in enumerate(ordres)])
    assert erreur(reponse) == (400, "DIFFERENT_PEOPLE", None)


async def test_rejeu_et_faux_defis(client: AsyncClient, modele: ModeleDeTetes, monkeypatch: pytest.MonkeyPatch) -> None:
    """Un défi déjà réussi, modifié, inventé ou expiré est refusé sans analyser une seule photo."""
    challenge, ordres = await demander(client)
    photos = [photo(ANGLES[o]) for o in ordres]
    assert (await envoyer(client, "enregistrer", challenge, photos)).status_code == 200
    calculs = modele.empreintes
    assert erreur(await envoyer(client, "enregistrer", challenge, photos)) == (400, "CHALLENGE_ALREADY_USED", None)
    assert erreur(await envoyer(client, "enregistrer", "invente", photos)) == (400, "INVALID_CHALLENGE", None)
    challenge, _ = await demander(client)
    fin = defi._maintenant() + 91
    monkeypatch.setattr(defi, "_maintenant", lambda: fin)
    assert erreur(await envoyer(client, "enregistrer", challenge, photos)) == (400, "CHALLENGE_EXPIRED", None)
    assert modele.empreintes == calculs


async def test_fichier_ou_token_faux_n_use_pas_le_defi(client: AsyncClient, modele: ModeleDeTetes) -> None:
    """Une erreur sans rapport avec le visage laisse le défi utilisable."""
    token = await reussir(client)
    challenge, ordres = await demander(client)
    bonnes = [photo(ANGLES[o]) for o in ordres]
    reponse = await envoyer(client, "verifier", challenge, bonnes, token_reference="faux")
    assert erreur(reponse) == (400, "INVALID_TOKEN", None)
    abimees = [bonnes[0], bonnes[1], b"pas une image", bonnes[3]]
    reponse = await envoyer(client, "verifier", challenge, abimees, token_reference=token)
    assert erreur(reponse) == (400, "IMAGE_CORRUPTED", 3)
    for nombre in (3, 5):
        reponse = await envoyer(client, "verifier", challenge, (bonnes * 2)[:nombre], token_reference=token)
        assert reponse.status_code == 422
    # Trop lourd en tout, même si chaque photo est permise
    lourdes = [bonnes[0] + bytes(2_700_000)] * 4
    reponse = await envoyer(client, "verifier", challenge, lourdes, token_reference=token)
    assert erreur(reponse) == (400, "IMAGE_TOO_LARGE", None)
    assert (await envoyer(client, "verifier", challenge, bonnes, token_reference=token)).json()["match_found"]


async def test_panne_du_modele(client: AsyncClient, modele: ModeleDeTetes, monkeypatch: pytest.MonkeyPatch) -> None:
    """Une panne donne 500, sans détail interne."""
    challenge, ordres = await demander(client)
    monkeypatch.setattr(modele, "detecter", lambda image: 1 / 0)
    reponse = await envoyer(client, "enregistrer", challenge, [photo(ANGLES[o]) for o in ordres])
    assert erreur(reponse) == (500, "MODEL_NOT_LOADED", None)
    assert "division" not in reponse.text


@pytest.mark.modele
async def test_une_photo_ne_reussit_jamais(client: AsyncClient, modele_charge: None, sample_image_bytes: bytes) -> None:
    """Avec les vrais modèles, une seule photo inclinée, recadrée ou en miroir échoue pour chaque suite d'ordres."""
    from services.controle_image import ImageRefusee
    from services.preuve_de_vie import verifier_photos

    image = cv2.imdecode(np.frombuffer(sample_image_bytes, np.uint8), cv2.IMREAD_COLOR)
    facteur = 640 / max(image.shape[:2])
    image = cv2.resize(image, None, fx=min(1, facteur), fy=min(1, facteur))
    hauteur, largeur = image.shape[:2]

    def feuille(degres: float) -> np.ndarray:
        """@returns la photo imprimée puis pivotée"""
        return cv2.warpPerspective(image, photo_plate(largeur, hauteur, degres, "vertical"), (largeur, hauteur))

    variantes = {
        "identique": (image, image),
        "pivotée": (feuille(40), feuille(-40)),
        "pivotée à l'envers": (feuille(-40), feuille(40)),
        "miroir": (cv2.flip(image, 1), image),
        "recadrée": (image[:, largeur // 10 :], image[:, : -largeur // 10]),
    }
    for nom, (gauche, droite) in variantes.items():
        fichiers = {
            sens: cv2.imencode(".jpg", vue)[1].tobytes()
            for sens, vue in ((Sens.FACE, image), (Sens.GAUCHE, gauche), (Sens.DROITE, droite))
        }
        for suite in defi._SUITES:
            ordres = defi._ordres(suite)
            with pytest.raises(ImageRefusee) as refus:
                verifier_photos([fichiers[o] for o in ordres], ordres)
            assert refus.value.photo == 2, (nom, suite, refus.value.code)


F, G, D = Sens.FACE, Sens.GAUCHE, Sens.DROITE


@pytest.mark.parametrize(
    ("ordres", "faibles", "accepte"),
    [
        # Gauche et droite montrent deux côtés du visage : se ressembler peu ne prouve rien (E-023)
        ((F, G, F, D), {(1, 3)}, True),
        ((F, D, G, F), {(1, 2)}, True),
        ((F, G, D, G), {(1, 2), (2, 3)}, True),
        # Chaque photo tournée doit ressembler à chaque photo de face
        ((F, G, F, D), {(0, 1)}, False),
        ((F, G, F, D), {(2, 3)}, False),
        ((F, G, F, D), {(1, 2)}, False),
        # Deux photos du même sens aussi
        ((F, G, F, D), {(0, 2)}, False),
        ((F, G, D, G), {(1, 3)}, False),
    ],
)
def test_photos_comparees(monkeypatch: pytest.MonkeyPatch, ordres: tuple[Sens, ...], faibles: set[tuple[int, int]], accepte: bool) -> None:
    """Dit quelles photos doivent se ressembler. L'empreinte simulée n'est que le numéro de la photo."""
    from services import preuve_de_vie

    angles = {F: 0.0, G: 40.0, D: -40.0}
    analyses = iter([Analyse(np.array([i], np.float32), tete(angles[o])) for i, o in enumerate(ordres)])
    monkeypatch.setattr(preuve_de_vie, "analyser_visage", lambda _: next(analyses))
    monkeypatch.setattr(preuve_de_vie, "meme_personne", lambda a, b, marge: (int(a[0]), int(b[0])) not in faibles)
    if accepte:
        assert len(preuve_de_vie.verifier_photos([b""] * 4, ordres)) == 4
    else:
        with pytest.raises(ImageRefusee) as refus:
            preuve_de_vie.verifier_photos([b""] * 4, ordres)
        assert (refus.value.code, refus.value.photo) == (ErrorCode.DIFFERENT_PEOPLE, None)

@pytest.mark.parametrize(
    ("ordres", "paire", "ressemblance", "accepte"),
    [
        # Tête tournée contre tête de face : la bonne personne se ressemble moins (E-025)
        ((F, G, F, D), (0, 1), 0.36, True),
        ((F, G, F, D), (2, 3), 0.36, True),
        ((F, G, F, D), (0, 1), 0.34, False),
        # Deux photos de face, ou du même côté : limite habituelle
        ((F, G, F, D), (0, 2), 0.39, False),
        ((F, G, D, G), (1, 3), 0.39, False),
    ],
)
def test_limite_selon_le_sens(
    monkeypatch: pytest.MonkeyPatch, ordres: tuple[Sens, ...], paire: tuple[int, int], ressemblance: float, accepte: bool
) -> None:
    """Une photo tournée a droit à un peu moins de ressemblance, les autres non."""
    from services import preuve_de_vie

    # Quatre empreintes dont une seule paire se ressemble peu
    produits = np.full((4, 4), 0.6) + 0.4 * np.eye(4)
    produits[paire] = produits[paire[::-1]] = ressemblance
    empreintes = np.linalg.cholesky(produits).astype(np.float32)
    angles = {F: 0.0, G: 40.0, D: -40.0}
    analyses = iter([Analyse(e, tete(angles[o])) for e, o in zip(empreintes, ordres, strict=True)])
    monkeypatch.setattr(preuve_de_vie, "analyser_visage", lambda _: next(analyses))
    if accepte:
        assert len(preuve_de_vie.verifier_photos([b""] * 4, ordres)) == 4
    else:
        with pytest.raises(ImageRefusee):
            preuve_de_vie.verifier_photos([b""] * 4, ordres)


@pytest.mark.parametrize(("face", "tournee", "attendu"), [(0.41, 0.36, True), (0.41, 0.34, False), (0.39, 0.9, False)])
def test_comparaison_au_token_selon_le_sens(face: float, tournee: float, attendu: bool) -> None:
    """De face, la limite habituelle. Sans les ordres, comme pour une pièce d'identité, elle vaut pour tout."""
    from services.preuve_de_vie import correspond

    def a(ressemblance: float) -> np.ndarray:
        """@returns une empreinte qui ressemble au token comme demandé"""
        return ressemblance * direction(0) + np.sqrt(1 - ressemblance**2, dtype=np.float32) * direction(1)

    empreintes = [a(face), a(tournee), a(face), a(tournee)]
    assert correspond(empreintes, direction(0), (F, G, F, D)) is attendu
    assert correspond(empreintes, direction(0)) is False


async def test_resultat_note_en_developpement(
    client: AsyncClient, modele: ModeleDeTetes, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Le PC note oui ou non pour relire un essai, en DEBUG seulement : jamais en production."""
    notes: list[tuple[str, dict[str, Any]]] = []
    token = await reussir(client)
    monkeypatch.setattr("services.preuve_de_vie.logger.debug", lambda m, extra: notes.append((m, extra["champs"])))
    for personne in (1, 2):
        challenge, ordres = await demander(client)
        await envoyer(client, "verifier", challenge, [photo(ANGLES[o], personne) for o in ordres], token_reference=token)
    assert [c for m, c in notes if m == "Personne comparée"] == [
        {"reconnue": True, "plus_faible": 1.0}, {"reconnue": False, "plus_faible": 0.0}
    ]
