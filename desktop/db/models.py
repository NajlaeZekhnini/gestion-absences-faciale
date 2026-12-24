from datetime import datetime

from sqlalchemy import (
    ARRAY, CheckConstraint, DateTime, Float, ForeignKey, String, Text,
    UniqueConstraint
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Classe(Base):
    __tablename__ = "classes"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(100))

    etudiants: Mapped[list["Etudiant"]] = relationship(back_populates="classe")


class Etudiant(Base):
    __tablename__ = "etudiants"

    id: Mapped[int] = mapped_column(primary_key=True)
    matricule: Mapped[str] = mapped_column(String(30), unique=True)
    nom: Mapped[str] = mapped_column(String(100))
    prenom: Mapped[str] = mapped_column(String(100))
    classe_id: Mapped[int] = mapped_column(ForeignKey("classes.id"))

    classe: Mapped["Classe"] = relationship(back_populates="etudiants")
    embeddings: Mapped[list["Embedding"]] = relationship(
        back_populates="etudiant", cascade="all, delete-orphan"
    )
    presences: Mapped[list["Presence"]] = relationship(
        back_populates="etudiant", cascade="all, delete-orphan"
    )


class Embedding(Base):
    __tablename__ = "embeddings"

    id: Mapped[int] = mapped_column(primary_key=True)
    etudiant_id: Mapped[int] = mapped_column(
        ForeignKey("etudiants.id", ondelete="CASCADE")
    )
    vecteur: Mapped[list[float]] = mapped_column(ARRAY(Float))

    etudiant: Mapped["Etudiant"] = relationship(back_populates="embeddings")


class Matiere(Base):
    __tablename__ = "matieres"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(100))


class Prof(Base):
    __tablename__ = "profs"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(100))
    prenom: Mapped[str] = mapped_column(String(100))


class Seance(Base):
    __tablename__ = "seances"

    id: Mapped[int] = mapped_column(primary_key=True)
    firebase_id: Mapped[str] = mapped_column(String(100), unique=True)
    classe_id: Mapped[int] = mapped_column(ForeignKey("classes.id"))
    matiere_id: Mapped[int] = mapped_column(ForeignKey("matieres.id"))
    prof_id: Mapped[int] = mapped_column(ForeignKey("profs.id"))
    date: Mapped[datetime] = mapped_column(DateTime)
    statut: Mapped[str] = mapped_column(String(20), default="en_attente")
    nb_inconnus: Mapped[int] = mapped_column(default=0)
    erreur: Mapped[str | None] = mapped_column(Text)  # message si statut = "erreur"

    classe: Mapped["Classe"] = relationship()
    matiere: Mapped["Matiere"] = relationship()
    prof: Mapped["Prof"] = relationship()
    presences: Mapped[list["Presence"]] = relationship(
        back_populates="seance", cascade="all, delete-orphan"
    )


class Presence(Base):
    __tablename__ = "presences"
    __table_args__ = (
        UniqueConstraint("seance_id", "etudiant_id"),
        CheckConstraint("statut IN ('present', 'absent')"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    seance_id: Mapped[int] = mapped_column(
        ForeignKey("seances.id", ondelete="CASCADE")
    )
    etudiant_id: Mapped[int] = mapped_column(
        ForeignKey("etudiants.id", ondelete="CASCADE")
    )
    statut: Mapped[str] = mapped_column(String(10))
    similarite: Mapped[float | None]

    seance: Mapped["Seance"] = relationship(back_populates="presences")
    etudiant: Mapped["Etudiant"] = relationship(back_populates="presences")