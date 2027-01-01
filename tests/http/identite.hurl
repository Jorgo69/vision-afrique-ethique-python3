# @ Author: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Create Time: Vendredi 01 Janvier 2027 16:18
# @ Description: Contrôle d'identité : attaques avec le vrai modèle. Le parcours réussi demande de vraies photos de têtes tournées, jamais mises dans le dépôt

POST {{base_url}}/appareils
HTTP 201
[Captures]
appareil: jsonpath "$.device_id"

POST {{base_url}}/face/defis
X-Device-ID: {{appareil}}
HTTP 201
[Captures]
defi: jsonpath "$.challenge"

# Pièce piégée : refus, et le défi reste utilisable
POST {{base_url}}/identite/verifier
X-Device-ID: {{appareil}}
[Multipart]
challenge: {{defi}}
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
piece: file,tests/fixtures/pieges/geante.png;
HTTP 400

# PDF abîmé : refus clair, et le défi reste utilisable
POST {{base_url}}/identite/verifier
X-Device-ID: {{appareil}}
[Multipart]
challenge: {{defi}}
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
piece: file,tests/fixtures/pieges/faux.pdf;
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "PDF_REFUSED"

# Une photo de la personne, montrée quatre fois avec une pièce juste : la preuve de vie arrête tout
POST {{base_url}}/identite/verifier
X-Device-ID: {{appareil}}
[Multipart]
challenge: {{defi}}
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
piece: file,tests/fixtures/test_face.jpg;
verso: file,tests/fixtures/piece_carte.heic;
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "WRONG_HEAD_POSITION"

# Le défi a servi
POST {{base_url}}/identite/verifier
X-Device-ID: {{appareil}}
[Multipart]
challenge: {{defi}}
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
piece: file,tests/fixtures/piece_carte.jpg;
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "CHALLENGE_ALREADY_USED"

# Pièce oubliée
POST {{base_url}}/identite/verifier
X-Device-ID: {{appareil}}
[Multipart]
challenge: {{defi}}
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
photos: file,tests/fixtures/test_face.jpg;
HTTP 422
