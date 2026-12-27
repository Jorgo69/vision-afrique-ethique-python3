# @ Author: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Create Time: Dimanche 27 Décembre 2026 10:57
# @ Description: Photo d'une page de cahier, avec le vrai moteur : lecture, renvoi, doublon

POST {{base_url}}/appareils
HTTP 201
[Captures]
appareil: jsonpath "$.device_id"

POST {{base_url}}/cahiers
X-Device-ID: {{appareil}}
HTTP 201
[Captures]
id: jsonpath "$.id"
cle: jsonpath "$.cle"

POST {{base_url}}/cahiers/{{id}}/photos
X-Device-ID: {{appareil}}
Authorization: Bearer {{cle}}
Idempotency-Key: photo-0001
[Multipart]
image: file,tests/fixtures/page_cahier.jpg;
HTTP 201
[Captures]
page: jsonpath "$.id"
[Asserts]
jsonpath "$.lu" count == 5
jsonpath "$.lignes" count == 3
jsonpath "$.lignes[0].ligne.client" == "Awa"
jsonpath "$.lignes[0].ligne.total" == 45000
jsonpath "$.lignes[0].constats[*].raison" includes "lecture_a_confirmer"
jsonpath "$.total" == 51000

# Renvoyée après une coupure : même page
POST {{base_url}}/cahiers/{{id}}/photos
X-Device-ID: {{appareil}}
Authorization: Bearer {{cle}}
Idempotency-Key: photo-0001
[Multipart]
image: file,tests/fixtures/page_cahier.jpg;
HTTP 201
[Asserts]
header "Idempotent-Replayed" == "true"
jsonpath "$.id" == "{{page}}"

# Envoyée une deuxième fois
POST {{base_url}}/cahiers/{{id}}/photos
X-Device-ID: {{appareil}}
Authorization: Bearer {{cle}}
Idempotency-Key: photo-0002
[Multipart]
image: file,tests/fixtures/page_cahier.jpg;
HTTP 409
[Asserts]
jsonpath "$.detail.error.code" == "PHOTO_ALREADY_SENT"
jsonpath "$.detail.error.page" == "{{page}}"

# Rien n'est entré dans les comptes
GET {{base_url}}/cahiers/{{id}}/ecritures
X-Device-ID: {{appareil}}
Authorization: Bearer {{cle}}
HTTP 200
[Asserts]
jsonpath "$.ecritures" count == 0
