"""
Lance les migrations sur la connexion fournie par cahier.stockage.base.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:12
@ Description: Aucun réglage propre : la base est toujours celle de l'API
"""
from alembic import context

from cahier.stockage.tables import metadonnees

# Alembic se lance avec cahier.stockage.base.preparer, au démarrage de l'API
context.configure(connection=context.config.attributes["connexion"], target_metadata=metadonnees)
context.run_migrations()
