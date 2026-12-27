# @ Author: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Create Time: Dimanche 27 Décembre 2026 10:26
# @ Description: Cahier : création, saisie, validation, correction, dettes, export, accès refusés

# Un appareil à part : ces demandes ne comptent pas avec celles des autres fichiers
POST {{base_url}}/appareils
HTTP 201
[Captures]
appareil: jsonpath "$.device_id"

# Créer un cahier
POST {{base_url}}/cahiers
X-Device-ID: {{appareil}}
HTTP 201
Cache-Control: no-store
[Captures]
cahier: jsonpath "$.id"
cle: jsonpath "$.cle"
secours: jsonpath "$.code_secours"

# Saisir une page : le zéro oublié est signalé, sans être corrigé d'office
POST {{base_url}}/cahiers/{{cahier}}/pages
X-Device-ID: {{appareil}}
Authorization: Bearer {{cle}}
Idempotency-Key: essai-page-1
{"lignes": [{"type": "vente", "client": "Awa", "article": "riz", "quantite": "2", "prix": 15000, "total": 3000}]}
HTTP 201
[Captures]
page: jsonpath "$.id"
[Asserts]
jsonpath "$.lignes[0].ligne.total" == 3000
jsonpath "$.lignes[0].suggestions[0].valeur" == 30000

# Corriger la page
PUT {{base_url}}/cahiers/{{cahier}}/pages/{{page}}
X-Device-ID: {{appareil}}
Authorization: Bearer {{cle}}
Idempotency-Key: essai-page-2
{"version": 1, "lignes": [{"type": "vente", "client": "Awa", "quantite": "2", "prix": 15000, "total": 30000, "paye": 20000, "reste": 10000}]}
HTTP 200
[Asserts]
jsonpath "$.version" == 2
jsonpath "$.lignes[0].constats" count == 1

# Valider sans accepter la date absente : refus, avec la ligne en cause
POST {{base_url}}/cahiers/{{cahier}}/pages/{{page}}/validation
X-Device-ID: {{appareil}}
Authorization: Bearer {{cle}}
Idempotency-Key: essai-page-3
{"version": 2, "acceptes": [[]]}
HTTP 422
[Asserts]
jsonpath "$.detail.error.code" == "VALIDATION_REFUSED"
jsonpath "$.detail.error.ligne" == 1

# Valider, puis renvoyer la même demande : une seule écriture
POST {{base_url}}/cahiers/{{cahier}}/pages/{{page}}/validation
X-Device-ID: {{appareil}}
Authorization: Bearer {{cle}}
Idempotency-Key: essai-page-4
[Options]
repeat: 2
{"version": 2, "acceptes": [[{"raison": "champ_absent", "champ": "date"}]]}
HTTP 201
[Asserts]
jsonpath "$.ecritures" count == 1
jsonpath "$.ecritures[0].numero" == 1

# Corriger l'écriture : l'ancienne reste visible
POST {{base_url}}/cahiers/{{cahier}}/ecritures/1/correction
X-Device-ID: {{appareil}}
Authorization: Bearer {{cle}}
Idempotency-Key: essai-page-5
{"ligne": {"type": "vente", "client": "=1+1", "total": 30000, "paye": 25000, "reste": 5000}, "acceptes": [{"raison": "champ_absent", "champ": "date"}], "motif": "somme mal lue"}
HTTP 201

GET {{base_url}}/cahiers/{{cahier}}/ecritures
X-Device-ID: {{appareil}}
Authorization: Bearer {{cle}}
HTTP 200
[Asserts]
jsonpath "$.ecritures" count == 3
jsonpath "$.ecritures[0].annulee_par" == 2

GET {{base_url}}/cahiers/{{cahier}}/dettes
X-Device-ID: {{appareil}}
Authorization: Bearer {{cle}}
HTTP 200
[Asserts]
jsonpath "$.total" == 5000

GET {{base_url}}/cahiers/{{cahier}}/export.csv
X-Device-ID: {{appareil}}
Authorization: Bearer {{cle}}
HTTP 200
[Asserts]
header "Content-Type" contains "text/csv"
body contains ";'=1+1;"

# Sans clé, puis avec une clé fausse
GET {{base_url}}/cahiers/{{cahier}}/dettes
X-Device-ID: {{appareil}}
HTTP 401

GET {{base_url}}/cahiers/{{cahier}}/dettes
X-Device-ID: {{appareil}}
Authorization: Bearer fausse
HTTP 404

# Code de secours : nouvelle clé, l'ancienne est bloquée
POST {{base_url}}/cahiers/{{cahier}}/recuperation
X-Device-ID: {{appareil}}
{"code_secours": "{{secours}}"}
HTTP 200
[Captures]
nouvelle: jsonpath "$.cle"

DELETE {{base_url}}/cahiers/{{cahier}}
X-Device-ID: {{appareil}}
Authorization: Bearer {{cle}}
HTTP 404

DELETE {{base_url}}/cahiers/{{cahier}}
X-Device-ID: {{appareil}}
Authorization: Bearer {{nouvelle}}
HTTP 204
