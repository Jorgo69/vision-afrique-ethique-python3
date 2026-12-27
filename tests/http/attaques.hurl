# @ Author: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Create Time: Samedi 26 Décembre 2026 13:12
# @ Description: Entrées hostiles : faux fichiers, tokens piégés, requêtes incomplètes
# @ Modified by: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Modified time: Samedi 26 Décembre 2026 21:46
# @ Modified by: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Modified time: Dimanche 27 Décembre 2026 08:57

# Texte déguisé en JPEG
POST {{base_url}}/face/tokenize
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
POST {{base_url}}/face/tokenize
[MultipartFormData]
image: file,tests/__init__.py; image/jpeg
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "IMAGE_CORRUPTED"

# GIF renommé en JPEG
POST {{base_url}}/face/tokenize
[MultipartFormData]
image: file,tests/fixtures/pieges/gif_deguise.jpg; image/jpeg
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "INVALID_IMAGE_FORMAT"

# Image géante dans un petit fichier (E-011)
POST {{base_url}}/face/tokenize
[MultipartFormData]
image: file,tests/fixtures/pieges/geante.png; image/jpeg
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "IMAGE_DIMENSIONS_TOO_LARGE"

# JPEG à 500 passes (E-014)
POST {{base_url}}/face/tokenize
[MultipartFormData]
image: file,tests/fixtures/pieges/passes.jpg; image/jpeg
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

# Token aux réglages piégés (E-009) : plusieurs minutes de calcul si l'API les acceptait,
# donc --max-time 120 ferait échouer cette requête
POST {{base_url}}/face/match
[MultipartFormData]
image: file,tests/fixtures/test_face.jpg; image/jpeg
token_reference: $argon2id$v=19$m=65536,t=4000,p=4$AAAAAAAAAAAAAAAAAAAAAA$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
HTTP 200
[Asserts]
jsonpath "$.match_found" == false

# Token absent
POST {{base_url}}/face/match
[MultipartFormData]
image: file,tests/fixtures/test_face.jpg; image/jpeg
HTTP 422

# Image absente
POST {{base_url}}/face/tokenize
HTTP 422

# Méthode interdite
GET {{base_url}}/face/tokenize
HTTP 405
