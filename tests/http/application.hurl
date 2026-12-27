# @ Author: Ibra Le Jorgo
# @ Email: ibralejorgo@gmail.com
# @ Create Time: Dimanche 27 Décembre 2026 11:08
# @ Description: Page du cahier et recuperation par le seul code de secours

GET {{base_url}}/application/
HTTP 200
[Asserts]
header "Content-Type" contains "text/html"
header "Content-Security-Policy" contains "frame-ancestors 'none'"
body contains "Mon cahier"

GET {{base_url}}/application/principal.js
HTTP 200
[Asserts]
header "Content-Type" contains "javascript"

GET {{base_url}}/application/%2e%2e/%2e%2e/app.py
HTTP 404

POST {{base_url}}/cahiers
HTTP 201
[Captures]
id: jsonpath "$.id"
code: jsonpath "$.code_secours"

POST {{base_url}}/cahiers/recuperation
{"code_secours": "{{code}}"}
HTTP 200
[Captures]
cle: jsonpath "$.cle"
[Asserts]
jsonpath "$.id" == "{{id}}"

DELETE {{base_url}}/cahiers/{{id}}
Authorization: Bearer {{cle}}
HTTP 204

POST {{base_url}}/cahiers/recuperation
{"code_secours": "{{code}}"}
HTTP 404
