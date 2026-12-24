import logging

from PySide6.QtCore import QDate
from PySide6.QtGui import QColor, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from services import seances as service
from ui.seance_detail_dialog import SeanceDetailDialog

logger = logging.getLogger(__name__)

COLONNES = ["Date", "Classe", "Matière", "Prof", "Statut", "Présents", "Absents"]
STATUTS = {"en_attente": "En attente", "en_cours": "En cours", "traitee": "Traitée"}


class SeancesPage(QWidget):
    def __init__(self):
        super().__init__()
        self.seances = []   # toutes les séances
        self.visibles = []  # celles affichées, après les filtres

        # 1) Barre du haut : filtre par classe et par date
        self.filtre_classe = QComboBox()
        self.filtre_classe.addItem("Toutes")
        self.filtrer_date = QCheckBox("Date :")
        self.filtre_date = QDateEdit(QDate.currentDate())
        self.filtre_date.setCalendarPopup(True)
        self.filtre_date.setEnabled(False)

        barre = QHBoxLayout()
        barre.addWidget(QLabel("Classe :"))
        barre.addWidget(self.filtre_classe)
        barre.addWidget(self.filtrer_date)
        barre.addWidget(self.filtre_date)
        barre.addStretch()

        # 2) Le tableau
        self.modele = QStandardItemModel(0, len(COLONNES))
        self.modele.setHorizontalHeaderLabels(COLONNES)
        self.tableau = QTableView()
        self.tableau.setModel(self.modele)
        self.tableau.verticalHeader().setVisible(False)
        self.tableau.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tableau.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tableau.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        disposition = QVBoxLayout(self)
        disposition.addLayout(barre)
        disposition.addWidget(self.tableau)

        # 3) Relier les signaux aux fonctions
        self.filtre_classe.currentTextChanged.connect(self.afficher)
        self.filtrer_date.toggled.connect(self.filtre_date.setEnabled)
        self.filtrer_date.toggled.connect(self.afficher)
        self.filtre_date.dateChanged.connect(self.afficher)
        self.tableau.doubleClicked.connect(self.ouvrir_detail)

    def rafraichir(self):
        """Recharge les séances depuis la base."""
        try:
            self.seances = service.lister_seances()
        except Exception as erreur:
            logger.error("Lecture des séances impossible : %s", erreur)
            QMessageBox.critical(self, "Base de données", "Impossible de lire les séances.")
            return

        # Mettre à jour la liste des classes sans perdre le choix actuel
        choix = self.filtre_classe.currentText()
        self.filtre_classe.blockSignals(True)
        self.filtre_classe.clear()
        self.filtre_classe.addItems(["Toutes"] + sorted({s["classe"] for s in self.seances}))
        self.filtre_classe.setCurrentText(choix)
        self.filtre_classe.blockSignals(False)
        self.afficher()

    def afficher(self):
        """Remplit le tableau avec les séances qui passent les filtres."""
        classe = self.filtre_classe.currentText()
        self.visibles = [s for s in self.seances if classe in ("Toutes", s["classe"])]
        if self.filtrer_date.isChecked():
            jour = self.filtre_date.date().toPython()
            self.visibles = [s for s in self.visibles if s["date"].date() == jour]

        self.modele.removeRows(0, self.modele.rowCount())
        for s in self.visibles:
            en_erreur = s["statut"] == "erreur"
            statut = f"Erreur : {s['erreur']}" if en_erreur else STATUTS[s["statut"]]
            valeurs = [f"{s['date']:%d/%m/%Y %H:%M}", s["classe"], s["matiere"], s["prof"],
                       statut, str(s["nb_presents"]), str(s["nb_absents"])]
            cases = [QStandardItem(v) for v in valeurs]
            if en_erreur:
                cases[4].setForeground(QColor("red"))
                cases[4].setToolTip(statut)
            self.modele.appendRow(cases)

    def ouvrir_detail(self, index):
        """Double-clic : ouvre la fenêtre avec les présents et les absents."""
        seance = self.visibles[index.row()]
        try:
            detail = service.detail_seance(seance["id"])
        except Exception as erreur:
            logger.error("Lecture du détail impossible : %s", erreur)
            QMessageBox.critical(self, "Base de données", "Impossible de lire cette séance.")
            return
        SeanceDetailDialog(self, seance, detail).exec()