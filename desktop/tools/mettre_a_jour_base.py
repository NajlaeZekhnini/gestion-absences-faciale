"""Met la base à jour SANS effacer les données. À lancer depuis desktop/ après un git pull :
python -m tools.mettre_a_jour_base
"""
from db.schema import appliquer_schema

if __name__ == "__main__":
    appliquer_schema()
    print("Base à jour (données conservées).")
