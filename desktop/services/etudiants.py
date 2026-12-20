from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from db.models import Classe, Embedding, Etudiant
from db.session import get_session


class MatriculeEnDouble(Exception):
    """Levée quand la base refuse un matricule déjà utilisé."""


def base_accessible() -> bool:
    """Renvoie True si PostgreSQL répond, False sinon."""
    try:
        with get_session() as session:
            session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def lister_classes() -> list[dict]:
    """Toutes les classes, triées par nom : [{"id": 1, "nom": "ITIRC4"}, ...]"""
    with get_session() as session:
        classes = session.scalars(select(Classe).order_by(Classe.nom)).all()
        return [{"id": c.id, "nom": c.nom} for c in classes]


def lister_etudiants() -> list[dict]:
    """Tous les étudiants, avec le nom de leur classe et l'état de leur visage."""
    nb_visages = (
        select(func.count(Embedding.id))
        .where(Embedding.etudiant_id == Etudiant.id)
        .scalar_subquery()
    )
    requete = (
        select(Etudiant, Classe.nom, nb_visages)
        .join(Classe, Etudiant.classe_id == Classe.id)
        .order_by(Etudiant.matricule)
    )
    with get_session() as session:
        lignes = session.execute(requete).all()
        return [
            {
                "id": etudiant.id,
                "matricule": etudiant.matricule,
                "nom": etudiant.nom,
                "prenom": etudiant.prenom,
                "classe_id": etudiant.classe_id,
                "classe": nom_classe,
                "a_visage": nombre > 0,
            }
            for etudiant, nom_classe, nombre in lignes
        ]


def ajouter_etudiant(matricule, nom, prenom, classe_id) -> None:
    try:
        with get_session() as session:
            session.add(
                Etudiant(matricule=matricule, nom=nom, prenom=prenom, classe_id=classe_id)
            )
    except IntegrityError:
        raise MatriculeEnDouble(matricule)


def modifier_etudiant(etudiant_id, matricule, nom, prenom, classe_id) -> None:
    try:
        with get_session() as session:
            etudiant = session.get(Etudiant, etudiant_id)
            etudiant.matricule = matricule
            etudiant.nom = nom
            etudiant.prenom = prenom
            etudiant.classe_id = classe_id
    except IntegrityError:
        raise MatriculeEnDouble(matricule)


def supprimer_etudiant(etudiant_id) -> None:
    with get_session() as session:
        etudiant = session.get(Etudiant, etudiant_id)
        if etudiant is not None:
            session.delete(etudiant)