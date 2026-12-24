from sqlalchemy import delete, func, select, text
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


def ajouter_embeddings(etudiant_id, vecteurs) -> None:
    """Enregistre une ou plusieurs empreintes (listes de 512 nombres) pour un étudiant."""
    with get_session() as session:
        for vecteur in vecteurs:
            session.add(Embedding(etudiant_id=etudiant_id, vecteur=vecteur))


def compter_embeddings(etudiant_id) -> int:
    """Nombre d'empreintes enregistrées pour un étudiant."""
    with get_session() as session:
        requete = select(func.count(Embedding.id)).where(Embedding.etudiant_id == etudiant_id)
        return session.scalar(requete)


def supprimer_embeddings(etudiant_id) -> int:
    """Supprime toutes les empreintes d'un étudiant. Renvoie combien ont été supprimées."""
    with get_session() as session:
        resultat = session.execute(delete(Embedding).where(Embedding.etudiant_id == etudiant_id))
        return resultat.rowcount


def embeddings_de_classe(classe_id):
    """Toutes les empreintes des étudiants d'une classe.

    Renvoie (ids, vecteurs) : une ligne par empreinte.
    ids = [etudiant_id, ...]   vecteurs = [[512 nombres], ...]
    """
    requete = (
        select(Embedding.etudiant_id, Embedding.vecteur)
        .join(Etudiant, Embedding.etudiant_id == Etudiant.id)
        .where(Etudiant.classe_id == classe_id)
    )
    with get_session() as session:
        lignes = session.execute(requete).all()
    ids = [etudiant_id for etudiant_id, _ in lignes]
    vecteurs = [vecteur for _, vecteur in lignes]
    return ids, vecteurs