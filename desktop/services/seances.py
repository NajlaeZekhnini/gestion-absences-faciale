from sqlalchemy import select, text

from db.models import Etudiant, Presence
from db.session import get_session


def lister_seances() -> list[dict]:
    """Toutes les séances, les plus récentes en premier (vue v_seances)."""
    with get_session() as session:
        lignes = session.execute(text("SELECT * FROM v_seances ORDER BY date DESC, id DESC"))
        return [dict(ligne) for ligne in lignes.mappings()]


def detail_seance(seance_id) -> dict:
    """Les étudiants d'une séance : {"presents": [...], "absents": [...]}"""
    requete = (
        select(Etudiant.nom, Etudiant.prenom, Presence.statut, Presence.similarite)
        .join(Presence, Presence.etudiant_id == Etudiant.id)
        .where(Presence.seance_id == seance_id)
        .order_by(Etudiant.nom, Etudiant.prenom)
    )
    detail = {"presents": [], "absents": []}
    with get_session() as session:
        for nom, prenom, statut, similarite in session.execute(requete):
            if statut == "present":
                detail["presents"].append({"nom": f"{nom} {prenom}", "score": similarite})
            else:
                detail["absents"].append({"nom": f"{nom} {prenom}"})
    return detail


if __name__ == "__main__":
    for s in lister_seances():
        print(f"{s['date']:%d/%m/%Y %H:%M} | {s['classe']} | {s['matiere']} | {s['statut']}"
              f" | {s['nb_presents']} présent(s), {s['nb_absents']} absent(s)")