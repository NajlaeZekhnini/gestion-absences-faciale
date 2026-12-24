from pathlib import Path

from db.models import Base
from db.session import engine

DOSSIER_SQL = Path(__file__).parent
FICHIERS_SQL = ("mises_a_jour.sql", "triggers_vues.sql")


def appliquer_schema() -> None:
    """Crée ce qui manque : tables, colonnes, triggers et vues. Garde les données."""
    Base.metadata.create_all(engine)
    with engine.begin() as connexion:
        for nom in FICHIERS_SQL:
            connexion.exec_driver_sql((DOSSIER_SQL / nom).read_text(encoding="utf-8"))
