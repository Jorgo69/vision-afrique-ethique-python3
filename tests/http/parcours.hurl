# @ Author: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Create Time: Dimanche 27 Décembre 2026 10:34
# @ Description: Suivi du parcours, avec et sans accord

POST {{base_url}}/appareils
HTTP 201
[Captures]
appareil: jsonpath "$.device_id"

# Sans accord : rien n'est gardé
POST {{base_url}}/parcours
X-Device-ID: {{appareil}}
{"ecrans": [{"ecran": "ecran_accueil"}]}
HTTP 200
[Asserts]
jsonpath "$.gardes" == 0

POST {{base_url}}/parcours
X-Device-ID: {{appareil}}
X-Suivi-Parcours: oui
{"ecrans": [{"ecran": "ecran_accueil", "il_y_a_s": 60}, {"ecran": "ecran_creation"}]}
HTTP 200
[Asserts]
jsonpath "$.gardes" == 2

# Étape vue par l'API elle-même
POST {{base_url}}/cahiers
X-Device-ID: {{appareil}}
X-Suivi-Parcours: oui
HTTP 201

# Texte libre refusé
POST {{base_url}}/parcours
X-Device-ID: {{appareil}}
X-Suivi-Parcours: oui
{"ecrans": [{"ecran": "Awa doit 5000"}]}
HTTP 422

DELETE {{base_url}}/parcours
X-Device-ID: {{appareil}}
HTTP 200
[Asserts]
jsonpath "$.effaces" == 3
