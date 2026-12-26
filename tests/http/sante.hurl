# @ Author: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Create Time: Samedi 26 Décembre 2026 13:12
# @ Description: L'API répond et annonce son état
# @ Modified by: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Modified time: Samedi 26 Décembre 2026 23:11

# Racine
GET {{base_url}}/
HTTP 200
[Asserts]
jsonpath "$.message" contains "API"
header "X-Request-ID" matches /^[0-9a-f-]{36}$/

# État détaillé
GET {{base_url}}/health
HTTP 200
[Asserts]
jsonpath "$.status" == "healthy"
jsonpath "$.model_loaded" isBoolean
jsonpath "$.version" == "1.0.0"
