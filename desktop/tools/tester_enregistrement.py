"""Enregistre une fausse séance (3 présents) pour tester PostgreSQL."""
from datetime import datetime

from sqlalchemy import text

from db.session import get_session
from services import etudiants
from services.attendance import ResultatSeance
from services.traitement_seance import enregistrer_resultat

classe = etudiants.lister_classes()[0]
eleves = [e for e in etudiants.lister_etudiants() if e["classe_id"] == classe["id"]]
infos = {"prof_id": 1, "classe_id": classe["id"], "matiere_id": 1,
         "date": datetime(2026, 12, 24, 10, 0)}
resultat = ResultatSeance(
    presents={e["id"]: 0.75 for e in eleves[:3]}, absents=[], inconnus=1
)
enregistrer_resultat("test-enregistrement", infos, resultat)

with get_session() as session:
    lignes = session.execute(text(
        "SELECT p.statut, COUNT(*) FROM presences p"
        " JOIN seances s ON s.id = p.seance_id"
        " WHERE s.firebase_id = 'test-enregistrement'"
        " GROUP BY p.statut ORDER BY p.statut"
    ))
    for statut, nombre in lignes:
        print(f"{statut} : {nombre}")