from sqlalchemy import select

from db.models import Presence, Seance
from db.session import get_session


def _preparer_seance(session, firebase_id, infos):
    """Retrouve la séance, ou la crée si elle n'existe pas encore."""
    seance = session.scalar(select(Seance).where(Seance.firebase_id == firebase_id))
    if seance is None:
        seance = Seance(firebase_id=firebase_id, **infos)
        session.add(seance)
    else:
        seance.presences.clear()  # on recommence : effacer les anciennes présences
    seance.statut = "en_cours"
    seance.erreur = None
    session.flush()  # envoie les changements à PostgreSQL
    return seance


def enregistrer_resultat(firebase_id, infos, resultat):
    """Enregistre la séance et ses présences. Tout passe, ou rien.

    infos    : {"prof_id", "classe_id", "matiere_id", "date"}
    resultat : le ResultatSeance renvoyé par analyser_seance
    """
    with get_session() as session:
        seance = _preparer_seance(session, firebase_id, infos)
        seance.nb_inconnus = resultat.inconnus
        for etudiant_id, similarite in resultat.presents.items():
            seance.presences.append(
                Presence(etudiant_id=etudiant_id, statut="present", similarite=similarite)
            )
        session.flush()
        # Le trigger PostgreSQL ajoute les absents quand le statut devient "traitee"
        seance.statut = "traitee"


def enregistrer_erreur(firebase_id, infos, message):
    """Garde la séance avec le statut "erreur" et le message."""
    with get_session() as session:
        seance = _preparer_seance(session, firebase_id, infos)
        seance.statut = "erreur"
        seance.erreur = message