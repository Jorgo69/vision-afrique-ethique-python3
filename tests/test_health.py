"""
Tests pour les endpoints de santé de l'API.
Ces tests vérifient que l'API démarre correctement.

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Samedi 26 Décembre 2026 12:46

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 08:57
"""

import pytest

# ============================================
# TEST 1 : Endpoint racine "/"
# ============================================

@pytest.mark.asyncio
async def test_root_endpoint(client):
    """
    Teste que l'endpoint racine répond correctement.

    Attend :
    - Status 200
    - Un message JSON
    """
    response = await client.get("/")

    # Vérifications
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "API" in data["message"]


# ============================================
# TEST 2 : Endpoint /health
# ============================================

@pytest.mark.modele
@pytest.mark.asyncio
async def test_health_endpoint(client, modele_charge):
    """
    Teste que l'endpoint /health répond correctement.

    Attend :
    - Status 200
    - model_loaded = True (ou la valeur attendue par votre logique)
    """
    response = await client.get("/health")

    # Vérifications
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["model_loaded"] is True
    assert "version" in data


# ============================================
# TEST 3 : /health avant tout chargement du modèle
# ============================================

@pytest.mark.asyncio
async def test_health_sans_modele(client, monkeypatch):
    """
    Vérifie que /health répond et annonce honnêtement un modèle non chargé.
    """
    # Simuler un démarrage à froid, même si un autre test a déjà chargé le modèle
    monkeypatch.setattr("services.face_extractor.MODELE", None)

    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["model_loaded"] is False
