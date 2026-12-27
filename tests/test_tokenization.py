"""
Tests pour l'endpoint /face/tokenize
Vérifie la génération de tokens sécurisés.

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 12:46

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 09:27
"""

import pytest

# ============================================
# TEST 1 : Tokenization Réussie
# ============================================

@pytest.mark.modele
@pytest.mark.asyncio
async def test_tokenize_success(client, sample_image_path):
    """
    Teste la génération de token avec une image valide.

    Attend :
    - Status 200
    - Token chiffré
    - Ni âge, ni genre, ni empreinte brute
    """
    with open(sample_image_path, "rb") as f:
        response = await client.post(
            "/face/tokenize",
            files={"image": ("test.jpg", f, "image/jpeg")}
        )

    # Vérifications
    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "success"
    # S'assurer qu'aucune autre donnée ne sort (sécurité, D-043)
    assert set(data) == {"status", "token"}

    # Version, modèle, repère de clé, contenu chiffré
    assert data["token"].startswith("v1.sface-2021dec.")


# ============================================
# TEST 2 : Token Unique par Image
# ============================================

@pytest.mark.modele
@pytest.mark.asyncio
async def test_tokenize_jamais_deux_fois_pareil(client, sample_image_path):
    """La même image donne deux tokens différents : comparer deux bases volées ne relie personne."""
    # Premier appel
    with open(sample_image_path, "rb") as f:
        response1 = await client.post(
            "/face/tokenize",
            files={"image": ("test.jpg", f, "image/jpeg")}
        )
    token1 = response1.json()["token"]

    # Deuxième appel avec la même image
    with open(sample_image_path, "rb") as f:
        response2 = await client.post(
            "/face/tokenize",
            files={"image": ("test.jpg", f, "image/jpeg")}
        )
    token2 = response2.json()["token"]

    assert token1 != token2


# ============================================
# TEST 3 : Tokenization sans Visage
# ============================================

@pytest.mark.modele
@pytest.mark.asyncio
async def test_tokenize_no_face(client, invalid_image_bytes):
    """
    Teste avec une image sans visage détectable.

    Attend :
    - Status 400 (Bad Request)
    - Message d'erreur clair
    """
    response = await client.post(
        "/face/tokenize",
        files={"image": ("test.jpg", invalid_image_bytes, "image/jpeg")}
    )

    assert response.status_code == 400
    data = response.json()

    # ✅ Nouveau format structuré
    assert "detail" in data
    assert "error" in data["detail"]

    error = data["detail"]["error"]
    assert error["code"] in ["IMAGE_CORRUPTED", "NO_FACE_DETECTED"]

    # Vérifier que le message mentionne le problème
    message_lower = error["message"].lower()
    assert "image" in message_lower or "visage" in message_lower


# ============================================
# TEST 4 : Tokenization sans Fichier
# ============================================

@pytest.mark.asyncio
async def test_tokenize_no_file(client):
    """
    Teste sans envoyer de fichier.

    Attend :
    - Status 422 (Validation Error)
    """
    response = await client.post("/face/tokenize")

    assert response.status_code == 422
