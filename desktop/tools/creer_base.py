import psycopg
from sqlalchemy.engine import make_url

from config import load_settings

# On lit DATABASE_URL dans .env et on la découpe en morceaux
url = make_url(load_settings().database_url)

# On se connecte à la base "postgres", qui existe toujours,
# pour pouvoir créer la nôtre
with psycopg.connect(
    host=url.host,
    port=url.port,
    user=url.username,
    password=url.password,
    dbname="postgres",
    autocommit=True,
) as connexion:
    connexion.execute(f'CREATE DATABASE "{url.database}"')

print(f"Base créée : {url.database}")