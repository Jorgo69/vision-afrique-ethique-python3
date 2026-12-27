> **Obsolète depuis le 27/12/2026** pour tout ce qui parle d'InsightFace, de `MODEL_NAME`, de l'âge, du genre ou de `/face/extract` : remplacés par YuNet et SFace (D-043, D-046). Texte gardé pour l'historique.

Demarrer le serveur
    `uvicorn app:app --reload`
Installation venv
    `sudo apt install python3.12-venv`
Activer l'environnement virtuel
    `source venv/bin/activate`

Desactiver l'environnment virtuel
`deactivate`

Installer les dependance dans l'environnment virtuel
    `pip install -r requirements.txt`

Pour InsightFace empecher l'erreur header h compilation code C++
    ` sudo apt install python3.12-dev`


#### Pour voir les versions
`pip list | grep -i "starlette\|fastapi"`
