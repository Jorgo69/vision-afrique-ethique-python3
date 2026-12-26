# @ Author: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Create Time: Samedi 26 Décembre 2026 13:12
# @ Description: Parcours complet avec le vrai modèle : extract, tokenize, match

# Analyse d'un visage
POST {{base_url}}/face/extract
[MultipartFormData]
image: file,tests/fixtures/test_face.jpg; image/jpeg
HTTP 200
[Asserts]
jsonpath "$.age" isInteger
jsonpath "$.gender" matches /^[MF]$/
jsonpath "$.embedding" count == 512

# Token : l'empreinte brute ne doit pas sortir
POST {{base_url}}/face/tokenize
[MultipartFormData]
image: file,tests/fixtures/test_face.jpg; image/jpeg
HTTP 200
[Captures]
token: jsonpath "$.token"
[Asserts]
jsonpath "$.token" startsWith "$argon2id$"
jsonpath "$.embedding" not exists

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
