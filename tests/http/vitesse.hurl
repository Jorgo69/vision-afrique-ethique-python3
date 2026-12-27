# @ Author: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Create Time: Samedi 26 Décembre 2026 22:06
# @ Description: Envois massifs : débit limité par adresse (F-08). Joué en dernier, car il bloque l'adresse une minute
# @ Modified by: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Modified time: Dimanche 27 Décembre 2026 08:57

# Épuiser les 30 demandes de la minute, en inventant une adresse
GET {{base_url}}/face/tokenize
X-Forwarded-For: 6.6.6.6
[Options]
repeat: 30
HTTP *

# La suivante est refusée, avec le délai à attendre
POST {{base_url}}/face/tokenize
X-Forwarded-For: 7.7.7.7
[MultipartFormData]
image: file,tests/fixtures/test_face.jpg; image/jpeg
HTTP 429
[Asserts]
jsonpath "$.detail.error.code" == "TOO_MANY_REQUESTS"
header "Retry-After" toInt > 0

# La surveillance répond toujours
GET {{base_url}}/health
HTTP 200

# À la même adresse, un appareil déclaré garde ses propres demandes
POST {{base_url}}/appareils
HTTP 201
[Captures]
appareil: jsonpath "$.device_id"

POST {{base_url}}/face/tokenize
X-Device-ID: {{appareil}}
[MultipartFormData]
image: file,tests/fixtures/test_face.jpg; image/jpeg
HTTP 200
