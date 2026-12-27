# @ Author: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Create Time: Samedi 26 Décembre 2026 13:12
# @ Description: Parcours complet avec le vrai modèle : tokenize, match, photos refusées
# @ Modified by: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Modified time: Dimanche 27 Décembre 2026 08:57

# Route retirée (D-043)
POST {{base_url}}/face/extract
[MultipartFormData]
image: file,tests/fixtures/test_face.jpg; image/jpeg
HTTP 404

# Token : ni empreinte brute, ni âge, ni genre
POST {{base_url}}/face/tokenize
[MultipartFormData]
image: file,tests/fixtures/test_face.jpg; image/jpeg
HTTP 200
[Captures]
token: jsonpath "$.token"
[Asserts]
jsonpath "$.token" startsWith "v1.sface-2021dec."
jsonpath "$.*" count == 2

# Autre fichier de la même personne, recadré, éclairci et recompressé : reconnu (E-001)
POST {{base_url}}/face/match
[MultipartFormData]
image: file,tests/fixtures/meme_visage.jpg; image/jpeg
token_reference: {{token}}
HTTP 200
[Asserts]
jsonpath "$.match_found" == true
jsonpath "$.*" count == 3

# Token modifié : refusé
POST {{base_url}}/face/match
[MultipartFormData]
image: file,tests/fixtures/test_face.jpg; image/jpeg
token_reference: {{token}}A
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "INVALID_TOKEN"

# Même fichier : reconnu
POST {{base_url}}/face/match
[MultipartFormData]
image: file,tests/fixtures/test_face.jpg; image/jpeg
token_reference: {{token}}
HTTP 200
[Asserts]
jsonpath "$.match_found" == true

# Autre personne : refusée
POST {{base_url}}/face/match
[MultipartFormData]
image: file,images/image2.jpg; image/jpeg
token_reference: {{token}}
HTTP 200
[Asserts]
jsonpath "$.match_found" == false

# Deux visages : impossible de savoir de qui est l'empreinte
POST {{base_url}}/face/tokenize
[MultipartFormData]
image: file,tests/fixtures/deux_visages.jpg; image/jpeg
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "MULTIPLE_FACES"

# Visage flou : deux inconnus flous se ressemblent trop
POST {{base_url}}/face/match
[MultipartFormData]
image: file,tests/fixtures/visage_flou.jpg; image/jpeg
token_reference: {{token}}
HTTP 400
[Asserts]
jsonpath "$.detail.error.code" == "FACE_BLURRY"
