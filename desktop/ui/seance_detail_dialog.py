from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QVBoxLayout,
)


class SeanceDetailDialog(QDialog):
    """Affiche les présents et les absents d'une séance."""

    def __init__(self, parent, seance, detail):
        super().__init__(parent)
        self.setWindowTitle(f"{seance['classe']} - {seance['matiere']}")
        self.resize(600, 420)
        disposition = QVBoxLayout(self)

        # 1) Les informations de la séance
        disposition.addWidget(QLabel(f"{seance['date']:%d/%m/%Y à %H:%M} - {seance['prof']}"))
        if seance["statut"] == "erreur":
            message = QLabel(f"Erreur : {seance['erreur']}")
            message.setStyleSheet("color: red")
            message.setWordWrap(True)
            disposition.addWidget(message)

        # 2) Les deux listes, côte à côte
        self.presents = QListWidget()
        for etudiant in detail["presents"]:
            score = etudiant["score"]
            texte = etudiant["nom"] if score is None else f"{etudiant['nom']} ({score:.0%})"
            self.presents.addItem(texte)
        self.absents = QListWidget()
        for etudiant in detail["absents"]:
            self.absents.addItem(etudiant["nom"])

        listes = QHBoxLayout()
        for titre, liste in (("Présents", self.presents), ("Absents", self.absents)):
            colonne = QVBoxLayout()
            colonne.addWidget(QLabel(f"{titre} ({liste.count()})"))
            colonne.addWidget(liste)
            listes.addLayout(colonne)
        disposition.addLayout(listes)

        # 3) Les visages inconnus et le bouton Fermer
        disposition.addWidget(QLabel(f"Visages inconnus : {seance['nb_inconnus']}"))
        boutons = QDialogButtonBox(QDialogButtonBox.Close)
        boutons.rejected.connect(self.reject)
        disposition.addWidget(boutons)