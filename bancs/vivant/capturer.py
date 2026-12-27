"""
Ouvre la page de capture sur ce PC, reliée à l'API.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:05
@ Description: python -m bancs.vivant.capturer, puis http://localhost:8020

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 11:15
"""
from pathlib import Path
from typing import Annotated

import uvicorn
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from api.dependances import acces_visage
from app import app as api
from bancs.vivant.captures import DOSSIER, Essai, compter, garder, relire
from services.face_extractor import preload_model
from services.pose import Sens

PAGE = Path("client/preuve-de-vie/index.html")
# Même plafond que l'API : la page lui envoie les mêmes photos
TAILLE_MAX = 10 * 1024 * 1024

serveur = FastAPI(title="Essais de preuve de vie", docs_url=None, redoc_url=None, openapi_url=None)


@serveur.get("/", include_in_schema=False)
async def page() -> FileResponse:
    """@returns la page de capture"""
    return FileResponse(PAGE)


@serveur.get("/essais")
def nombre() -> dict[str, int]:
    """@returns combien d'essais de chaque type sont déjà gardés"""
    return compter(list(relire(DOSSIER)))


@serveur.post("/essais", status_code=201)
def ajouter(
    accord: Annotated[bool, Form()],
    personne: Annotated[str, Form()],
    type_essai: Annotated[str, Form()],
    ordres: Annotated[list[Sens], Form()],
    photos: Annotated[list[UploadFile], File(max_length=4)],
) -> dict[str, int]:
    """
    Garde les photos d'un essai sur ce PC, réussi ou non : les échecs comptent aussi.

    @throws HTTPException 400 sans l'accord de la personne, ou si l'essai est mal formé
    """
    if not accord:
        raise HTTPException(400, "Sans accord, rien n'est gardé")
    if sum(photo.size or 0 for photo in photos) > TAILLE_MAX:
        raise HTTPException(400, "Photos trop lourdes")
    contenus = tuple(photo.file.read() for photo in photos)
    try:
        garder(Essai(personne, type_essai, tuple(ordres), contenus), DOSSIER)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return compter(list(relire(DOSSIER)))


# L'API complète, avec ses vraies limites : la page la voit comme une application la verrait
serveur.mount("/api", api)


if __name__ == "__main__":
    # Le démarrage d'une application montée n'est pas joué : vérifier les modèles ici
    preload_model()
    print("Ouvrez http://localhost:8020 dans un navigateur, sur ce PC. Ctrl+C pour arrêter.")
    # La page n'a pas de clé à montrer. Ici et pas plus haut : importer ce fichier ne doit rien ouvrir
    api.dependency_overrides[acces_visage] = lambda: None
    # Ce PC seulement : la page montre des visages, et le navigateur refuse la caméra ailleurs sans HTTPS
    uvicorn.run(serveur, host="127.0.0.1", port=8020, proxy_headers=False, access_log=False)
