"""
Télécharge llama.cpp et les cinq modèles de vlm.py : environ 8 Go.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Vendredi 01 Janvier 2027 16:30
@ Description: À part de preparer.py, car aucun de ces modèles n'est retenu pour l'API (D-064)
"""
import shutil
import sys
import tarfile
import urllib.request
from hashlib import file_digest
from pathlib import Path

from bancs.ocr.vlm import MODELES, VLM

_HF = "https://huggingface.co"
_SOMA = f"{_HF}/AminiTech/Soma-1X-lite-GGUF/resolve/1f69046c9f5e9cd3c5004cbcfe233ac845274812"
_CONSIGNES = f"{_HF}/AminiTech/Soma-1X-lite/resolve/47f839de4ea6255e30dc4c265d7d6faba3cd9b97"
_GLM = f"{_HF}/ggml-org/GLM-OCR-GGUF/resolve/65a42de1148dbed2297e922b5dbc7d9b70c36578"
_LIGHTON = f"{_HF}/ggml-org/LightOnOCR-2-1B-GGUF/resolve/7d4daf70c2856a155b1413def00f4ae59843a9cf"
_PADDLE = f"{_HF}/PaddlePaddle/PaddleOCR-VL-1.8-GGUF/resolve/160d75aebaf1c56c6bd3b8b195e14d2a2b9b52a2"
_OVIS = f"{_HF}/bartowski/ATH-MaaS_OvisOCR2-GGUF/resolve/ab22420f3d44201d3aa5a62ca49a665a46b507e9"

LLAMA = (
    "https://github.com/ggml-org/llama.cpp/releases/download/b13880/llama-b13880-bin-ubuntu-x64.tar.gz",
    "968a0f3ce8e134d4495c13cbe3eedbbbd3f41e5955024181b2bdbf8d9d5cb2f6",
)
# Versions figées et vérifiées par empreinte, comme dans preparer.py. Licences Apache-2.0, sauf GLM et llama.cpp : MIT
FICHIERS = {
    "soma.gguf": (f"{_SOMA}/Soma-1X-lite-Q8_0.gguf", "389ee2aa6aa08f22b701f8fe7c208d5de94e44950a0ce6c6ef95e175de8cb901"),
    "soma-mmproj.gguf": (
        f"{_SOMA}/mmproj-Soma-1X-lite-F16.gguf", "396820816a231080b34e53f85ceee02728f393c1bc5cdf627205234591004a38"),
    "soma_system.txt": (f"{_CONSIGNES}/system_prompt.txt", "3b4b563a5aeb42253f01203022f8ac290b9c8c2a52032e60898edf54f0253f6f"),
    "soma_user.txt": (f"{_CONSIGNES}/user_prompt.txt", "9fe5766490fa1e5394c6bd13d1e804303e0cb6bd86c887394acde91022b8bcd2"),
    "glm.gguf": (f"{_GLM}/GLM-OCR-Q8_0.gguf", "45bc244a6446aff850521dc41f18bc8d7105ad5f0c2c8c28af04e7cc4f4d50b1"),
    "glm-mmproj.gguf": (f"{_GLM}/mmproj-GLM-OCR-Q8_0.gguf", "9c4b58e33e316ed142eb5dcb41abec3844d3e6e5dc361ffb782c3fa9d175141f"),
    "lighton.gguf": (f"{_LIGHTON}/LightOnOCR-2-1B-Q8_0.gguf", "f4cfc0ea9765a4cac22a235191c48aefa94df223419f5ab658b6201f36206d58"),
    "lighton-mmproj.gguf": (
        f"{_LIGHTON}/mmproj-LightOnOCR-2-1B-Q8_0.gguf", "e9b45eb85b0f0afb3cc138236eec7adb75879420130e5e2049ee9af3f24e337f"),
    "paddle.gguf": (f"{_PADDLE}/PaddleOCR-VL-1.8-GGUF.gguf", "01583c92c074f87c87b6b79f40097848fdc79c752eb312dd77dfed4af61414ac"),
    "paddle-mmproj.gguf": (
        f"{_PADDLE}/PaddleOCR-VL-1.8-GGUF-mmproj.gguf", "7562bdda11508e21e988791409a01b2e65a7e7dd97d8ecd5baec475ec76ab567"),
    "ovis.gguf": (f"{_OVIS}/ATH-MaaS_OvisOCR2-Q8_0.gguf", "8ca48f886bcd5f33636be25c935f07e0d2a83e839d9bce29c7fd3e4bfb344d33"),
    "ovis-mmproj.gguf": (
        f"{_OVIS}/mmproj-ATH-MaaS_OvisOCR2-f16.gguf", "4e0e9cb9d79dd0f423ba152a51816aa82a1f1a9d1a0190b6f67b2cd4cc5dd681"),
}  # fmt: skip


def telecharger(url: str, empreinte: str, chemin: Path) -> None:
    """
    Récupère un fichier absent, puis le vérifie.

    @throws SystemExit si le fichier ne correspond pas à l'empreinte attendue
    """
    if not chemin.exists():
        # Nom provisoire : un téléchargement coupé ne passe pas pour un fichier complet
        provisoire = chemin.with_name(f"{chemin.name}.part")
        with urllib.request.urlopen(url, timeout=60) as reponse, provisoire.open("wb") as sortie:  # noqa: S310 (adresses https fixes)
            shutil.copyfileobj(reponse, sortie)
        provisoire.rename(chemin)
    with chemin.open("rb") as fichier:
        if file_digest(fichier, "sha256").hexdigest() != empreinte:
            raise SystemExit(f"{chemin.name} ne correspond pas à l'empreinte attendue : supprimez-le et vérifiez la source")
    print(f"{chemin.name} prêt", flush=True)


def main(debuts: list[str]) -> None:
    """@param debuts - début des fichiers voulus, par exemple « lighton ». Vide : les cinq modèles"""
    VLM.mkdir(parents=True, exist_ok=True)
    if not (MODELES / "llama" / "llama-server").exists():
        archive = MODELES / "llama.tar.gz"
        telecharger(*LLAMA, archive)
        with tarfile.open(archive) as contenu:
            contenu.extractall(MODELES, filter="data")
        # L'archive contient un seul dossier, au nom de la version
        (MODELES / "llama-b13880").rename(MODELES / "llama")
        archive.unlink()
    for nom, source in FICHIERS.items():
        if not debuts or nom.startswith(tuple(debuts)):
            telecharger(*source, VLM / nom)


if __name__ == "__main__":
    main(sys.argv[1:])
