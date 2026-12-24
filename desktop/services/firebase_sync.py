import firebase_admin
from firebase_admin import credentials, firestore
from sqlalchemy import select

from config import load_settings
from db.models import Classe, Matiere, Prof
from db.session import get_session


def connecter():
    """Se connecte à Firebase une seule fois et renvoie la base Firestore."""
    try:
        firebase_admin.get_app()
    except ValueError:  # pas encore connecté
        cle = credentials.Certificate(load_settings().firebase_credentials)
        firebase_admin.initialize_app(cle)
    return firestore.client()


def publier_listes(db):
    """Copie les profs, classes et matières de PostgreSQL vers Firestore."""
    with get_session() as session:
        listes = {
            "profs": {p.id: {"nom": p.nom, "prenom": p.prenom}
                      for p in session.scalars(select(Prof))},
            "classes": {c.id: {"nom": c.nom} for c in session.scalars(select(Classe))},
            "matieres": {m.id: {"nom": m.nom} for m in session.scalars(select(Matiere))},
        }

    for collection, lignes in listes.items():
        for identifiant, valeurs in lignes.items():
            # Même id dans Firestore et dans PostgreSQL
            db.collection(collection).document(str(identifiant)).set(valeurs, merge=True)
        print(f"{collection} : {len(lignes)} publié(s)")


if __name__ == "__main__":
    publier_listes(connecter())