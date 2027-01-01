# @ Author: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Create Time: Dimanche 27 Décembre 2026 09:59
# @ Description: Preuve de vie : attaques avec le vrai modèle. Le parcours réussi demande de vraies photos de têtes tournées, jamais mises dans le dépôt

# Un appareil à part : ces demandes ne comptent pas avec celles des autres fichiers
POST {{base_url}}/appareils
HTTP 201
[Captures]
appareil: jsonpath "$.device_id"

# Un défi : quatre mouvements, le premier de face
POST {{base_url}}/face/defis
X-Device-ID: {{appareil}}
HTTP 201
Cache-Control: no-store
[Captures]
defi: jsonpath "$.challenge"
[Asserts]
jsonpath "$.moves" count == 4
jsonpath "$.moves[0]" == "face"
jsonpath "$.expires_in" == 90

# Trois photos seulement : refus, et le défi reste utilisable
POST {{base_url}}/face/enregistrer
X-Device-ID: {{appareil}}
[Multipart]
challenge: {{defi}}
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
HTTP 422

# La même photo quatre fois : refus
POST {{base_url}}/face/enregistrer
X-Device-ID: {{appareil}}
[Multipart]
challenge: {{defi}}
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "WRONG_HEAD_POSITION"
jsonpath "$.detail.error.photo" == 2

# Rejeu du même défi
POST {{base_url}}/face/enregistrer
X-Device-ID: {{appareil}}
[Multipart]
challenge: {{defi}}
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "CHALLENGE_ALREADY_USED"

# Défi inventé
POST {{base_url}}/face/enregistrer
X-Device-ID: {{appareil}}
[Multipart]
challenge: d1.AAAAAAAAAAAAAAAAAAAAAA.fgdf.9999999999.0000000000000000000000000000000000000000000000000000000000000000
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "INVALID_CHALLENGE"

# Token faux : refusé avant tout
POST {{base_url}}/face/verifier
X-Device-ID: {{appareil}}
[Multipart]
challenge: {{defi}}
token_reference: faux
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "INVALID_TOKEN"

# Fichier piégé en troisième place : son numéro est donné
POST {{base_url}}/face/enregistrer
X-Device-ID: {{appareil}}
[Multipart]
challenge: {{defi}}
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/pieges/geante.png;
photos: file,tests/fixtures/test_face.jpg;
HTTP 400
[Asserts]
jsonpath "$.detail.error.photo" == 3

# Guidage en direct : un visage de face, puis un fichier faux
POST {{base_url}}/face/guide
X-Device-ID: {{appareil}}
[Multipart]
photo: file,tests/fixtures/test_face.jpg;
HTTP 200
[Asserts]
jsonpath "$.problem" == null
jsonpath "$.direction" == "face"

POST {{base_url}}/face/guide
X-Device-ID: {{appareil}}
[Multipart]
photo: file,tests/fixtures/visage_flou.jpg;
HTTP 200
[Asserts]
jsonpath "$.problem" == "flou"

POST {{base_url}}/face/guide
X-Device-ID: {{appareil}}
[Multipart]
photo: file,tests/fixtures/pieges/faux.pdf; image/jpeg
HTTP 400
