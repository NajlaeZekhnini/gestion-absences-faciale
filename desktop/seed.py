"""Crée les tables et insère des données de test. ATTENTION : vide tout avant."""
from datetime import datetime
from pathlib import Path

import numpy as np
from sqlalchemy import text

from db.models import (
    Base, Classe, Embedding, Etudiant, Matiere, Presence, Prof, Seance
)
from db.session import engine, get_session

SQL_FILE = Path(__file__).parent / "db" / "triggers_vues.sql"
NOMS = ["Alami", "Bennani", "Chraibi", "Daoudi", "El Fassi",
        "Filali", "Guessous", "Hamdi", "Idrissi", "Jabri"]
PRENOMS = ["Sara", "Youssef", "Imane", "Omar", "Salma",
           "Mehdi", "Nadia", "Karim", "Hiba", "Anas"]


def faux_embedding(rng) -> list[float]:
    """512 nombres aléatoires, normalisés (longueur du vecteur = 1)."""
    vecteur = rng.normal(size=512)
    return (vecteur / np.linalg.norm(vecteur)).tolist()


def main() -> None:
    # Créer les tables, puis les triggers et les vues
    Base.metadata.create_all(engine)
    with engine.begin() as connexion:
        connexion.exec_driver_sql(SQL_FILE.read_text(encoding="utf-8"))

    rng = np.random.default_rng(42)

    with get_session() as session:
        # 1. Vider les 7 tables et remettre les id à 1
        tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
        session.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))

        # 2. Classes, matières, profs
        classes = [Classe(nom="Classe A"), Classe(nom="Classe B")]
        matieres = [Matiere(nom=n) for n in ("Python", "Réseaux", "Mathématiques")]
        profs = [Prof(nom="Tazi", prenom="Ahmed"), Prof(nom="Berrada", prenom="Laila")]
        session.add_all(classes + matieres + profs)

        # 3. 20 étudiants (10 par classe), avec un faux visage chacun
        etudiants = []
        for i in range(20):
            etudiants.append(Etudiant(
                matricule=f"ETU{i + 1:03d}",
                nom=NOMS[i % 10],
                prenom=PRENOMS[(i + i // 10) % 10],
                classe=classes[i // 10],
                embeddings=[Embedding(vecteur=faux_embedding(rng))],
            ))
        session.add_all(etudiants)

        # 4. Une séance de test pour la Classe A : on enregistre 8 présents
        seance = Seance(
            firebase_id="seance-test-001", classe=classes[0], matiere=matieres[0],
            prof=profs[0], date=datetime(2026, 1, 12, 9, 0),
        )
        for etudiant in etudiants[:8]:
            seance.presences.append(
                Presence(etudiant=etudiant, statut="present", similarite=0.80)
            )
        session.add(seance)
        session.flush()  # envoie les INSERT à PostgreSQL

        # 5. Séance traitée : le trigger ajoute les 2 absents tout seul
        seance.statut = "traitee"

    print("Seed terminé : 2 classes, 20 étudiants, 3 matières, 2 profs, 1 séance.")


if __name__ == "__main__":
    main()