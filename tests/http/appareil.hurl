# @ Author: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Create Time: Samedi 26 Décembre 2026 23:28
# @ Description: Numéro d'appareil : création, usage, falsification

# Premier lancement de l'application
POST {{base_url}}/appareils
HTTP 201
[Captures]
appareil: jsonpath "$.device_id"
[Asserts]
header "Cache-Control" == "no-store"

# Analyse avec ce numéro
POST {{base_url}}/face/tokenize
X-Device-ID: {{appareil}}
[MultipartFormData]
image: file,tests/fixtures/test_face.jpg; image/jpeg
HTTP 200

# Numéro modifié
POST {{base_url}}/face/tokenize
X-Device-ID: {{appareil}}x
[MultipartFormData]
image: file,tests/fixtures/test_face.jpg; image/jpeg
HTTP 401
[Asserts]
jsonpath "$.detail.error.code" == "INVALID_DEVICE_ID"

# Renouvellement avec un numéro faux
POST {{base_url}}/appareils
X-Device-ID: faux
HTTP 201
[Asserts]
jsonpath "$.device_id" != "{{appareil}}"
