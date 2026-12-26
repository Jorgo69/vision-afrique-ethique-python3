"""
Réglages communs des tests du cahier.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Samedi 26 Décembre 2026 14:00
@ Description: Profil Hypothesis sans limite de temps par exemple
"""
from hypothesis import settings

# Un PC chargé ralentit certains exemples : la durée ne doit pas faire échouer un test juste
settings.register_profile("cahier", deadline=None)
settings.load_profile("cahier")
