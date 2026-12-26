# @ Author: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Create Time: Samedi 26 Décembre 2026 13:12
# @ Description: Entrées hostiles : faux fichiers, tokens piégés, requêtes incomplètes

# Texte déguisé en JPEG
POST {{base_url}}/face/extract
[MultipartFormData]
image: file,tests/http/README.md; image/jpeg
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "IMAGE_CORRUPTED"

# Type de fichier interdit
POST {{base_url}}/face/tokenize
[MultipartFormData]
image: file,tests/http/README.md; text/html
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "INVALID_IMAGE_FORMAT"

# Fichier vide
POST {{base_url}}/face/extract
[MultipartFormData]
image: file,tests/__init__.py; image/jpeg
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "IMAGE_CORRUPTED"

# Injection SQL dans le token
POST {{base_url}}/face/match
[MultipartFormData]
image: file,tests/fixtures/test_face.jpg; image/jpeg
token_reference: ' OR 1=1 --
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "INVALID_TOKEN_FORMAT"

# Injection HTML dans le token : jamais renvoyée dans la réponse
POST {{base_url}}/face/match
[MultipartFormData]
image: file,tests/fixtures/test_face.jpg; image/jpeg
token_reference: <script>alert(1)</script>
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "INVALID_TOKEN_FORMAT"
body not contains "<script>"

# Token absent
POST {{base_url}}/face/match
[MultipartFormData]
image: file,tests/fixtures/test_face.jpg; image/jpeg
HTTP 422

# Image absente
POST {{base_url}}/face/extract
HTTP 422

# Méthode interdite
GET {{base_url}}/face/extract
HTTP 405
