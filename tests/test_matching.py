"""
Tests pour l'endpoint /face/match
Vérifie la correspondance entre visages et tokens.

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 12:46

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 09:27
"""

import cv2
import numpy as np
import pytest

from security import chiffrer_empreinte

# ============================================
# TEST 1 : Match Réussi (Même Personne)
# ============================================

@pytest.mark.modele
@pytest.mark.asyncio
async def test_match_same_person(client, sample_image_path):
    """
    Teste qu'une image matche avec son propre token.

    Scénario :
    1. Générer un token depuis l'image
    2. Vérifier que l'image matche avec ce token
    """
    # Étape 1 : Générer le token
    with open(sample_image_path, "rb") as f:
        tokenize_response = await client.post(
            "/face/tokenize",
            files={"image": ("test.jpg", f, "image/jpeg")}
        )

    assert tokenize_response.status_code == 200
    token = tokenize_response.json()["token"]

    # Étape 2 : Vérifier le match
    with open(sample_image_path, "rb") as f:
        match_response = await client.post(
            "/face/match",
            files={"image": ("test.jpg", f, "image/jpeg")},
            data={"token_reference": token}
        )

    # Vérifications
    assert match_response.status_code == 200
    data = match_response.json()

    assert data["status"] == "success"
    assert data["match_found"] is True
    assert "Correspondance" in data["detail"] or "vérifiée" in data["detail"]


# ============================================
# TEST 2 : Match Échoue (Token Invalide)
# ============================================

@pytest.mark.asyncio
async def test_match_invalid_token(client, sample_image_path):
    """
    Teste avec un token invalide (mauvais format).

    Attend :
    - Status 422 ou 400
    - Message d'erreur clair
    """
    fake_token = "invalid_token_format"

    with open(sample_image_path, "rb") as f:
        response = await client.post(
            "/face/match",
            files={"image": ("test.jpg", f, "image/jpeg")},
            data={"token_reference": fake_token}
        )

    # Devrait rejeter le token invalide
    assert response.status_code in [400, 422]
    data = response.json()
    assert "detail" in data


# ============================================
# TEST 3 : Match sans Token
# ============================================

@pytest.mark.asyncio
async def test_match_no_token(client, sample_image_path):
    """
    Teste sans fournir de token_reference.

    Attend :
    - Status 422 (Validation Error)
    """
    with open(sample_image_path, "rb") as f:
        response = await client.post(
            "/face/match",
            files={"image": ("test.jpg", f, "image/jpeg")}
        )

    assert response.status_code == 422


# ============================================
# TEST 4 : Match sans Image
# ============================================

@pytest.mark.asyncio
async def test_match_no_image(client):
    """
    Teste sans fournir d'image.

    Attend :
    - Status 422 (Validation Error)
    """
    fake_token = "v1.sface-2021dec.test"

    response = await client.post(
        "/face/match",
        data={"token_reference": fake_token}
    )

    assert response.status_code == 422


# ============================================
# TEST 5 : Match avec Image sans Visage
# ============================================

@pytest.mark.modele
@pytest.mark.asyncio
async def test_match_no_face_in_image(client, invalid_image_bytes):
    """
    Teste avec une image sans visage détectable.

    Attend :
    - Status 400
    - Message d'erreur clair
    """
    fake_token = chiffrer_empreinte(np.eye(1, 128, dtype=np.float32)[0])

    response = await client.post(
        "/face/match",
        files={"image": ("test.jpg", invalid_image_bytes, "image/jpeg")},
        data={"token_reference": fake_token}
    )

    assert response.status_code == 400
    data = response.json()
    # ✅ Nouveau format structuré
    assert "detail" in data
    assert "error" in data["detail"]

    error = data["detail"]["error"]
    assert error["code"] in ["IMAGE_CORRUPTED", "NO_FACE_DETECTED"]

    # Vérifier que le message est clair
    message_lower = error["message"].lower()
    assert "image" in message_lower or "visage" in message_lower


# ============================================
# TEST 6 : Reconnaître une personne et non un fichier (E-001 corrigé)
# ============================================

async def comparer(client, reference, photo):
    """Crée le token d'une photo, puis lui compare l'autre."""
    creation = await client.post("/face/tokenize", files={"image": ("a.jpg", reference, "image/jpeg")})
    creation.raise_for_status()
    reponse = await client.post(
        "/face/match",
        files={"image": ("b.jpg", photo, "image/jpeg")},
        data={"token_reference": creation.json()["token"]},
    )
    reponse.raise_for_status()
    return reponse.json()["match_found"]


@pytest.mark.modele
async def test_match_meme_photo_recompressee(client, sample_image_bytes, image_recompressee_bytes):
    """La même photo recompressée est reconnue. C'était le défaut E-001."""
    assert await comparer(client, sample_image_bytes, image_recompressee_bytes) is True


@pytest.mark.modele
@pytest.mark.parametrize(
    "modifier",
    [lambda i: np.clip(i * 1.4, 0, 255).astype(np.uint8), lambda i: i[40:-40, 30:-30], lambda i: i[:, ::-1]],
    ids=["eclaircie", "recadree", "miroir"],
)
async def test_match_photo_modifiee(client, sample_image_bytes, modifier):
    """Les retouches courantes n'empêchent pas la reconnaissance."""
    photo = cv2.imdecode(np.frombuffer(sample_image_bytes, np.uint8), cv2.IMREAD_COLOR)
    modifiee = cv2.imencode(".jpg", modifier(photo))[1].tobytes()
    assert await comparer(client, sample_image_bytes, modifiee) is True


@pytest.mark.modele
@pytest.mark.parametrize("numero", [2, 3])
async def test_match_autre_personne(client, sample_image_bytes, numero):
    """Une autre personne est refusée, dans les deux sens."""
    with open(f"images/image{numero}.jpg", "rb") as f:
        autre = f.read()
    assert await comparer(client, sample_image_bytes, autre) is False
    assert await comparer(client, autre, sample_image_bytes) is False
