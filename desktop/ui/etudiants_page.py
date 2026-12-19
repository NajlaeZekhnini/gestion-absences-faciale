from PySide6.QtCore import QSortFilterProxyModel, Qt
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QTableView,
    QVBoxLayout,
    QWidget,
)

# Fausses données, en attendant la base de KAN-15
ETUDIANTS_FICTIFS = [
    {"matricule": "E001", "nom": "Alaoui", "prenom": "Sara", "classe": "ITIRC4-A", "a_visage": True},
    {"matricule": "E002", "nom": "Bennani", "prenom": "Youssef", "classe": "ITIRC4-A", "a_visage": False},
    {"matricule": "E003", "nom": "Chafik", "prenom": "Imane", "classe": "ITIRC4-B", "a_visage": True},
    {"matricule": "E004", "nom": "Douiri", "prenom": "Omar", "classe": "ITIRC4-B", "a_visage": False},
    {"matricule": "E005", "nom": "El Idrissi", "prenom": "Salma", "classe": "ITIRC4-A", "a_visage": True},
]

COLONNES = ["Matricule", "Nom", "Prénom", "Classe", "Visage"]


class FiltreEtudiants(QSortFilterProxyModel):
    """Décide quelles lignes du tableau sont affichées."""

    def __init__(self):
        super().__init__()
        self.texte = ""
        self.classe = "Toutes"

    def definir_texte(self, texte):
        self.texte = texte.strip().lower()
        self.invalidateFilter()

    def definir_classe(self, classe):
        self.classe = classe
        self.invalidateFilter()

    def filterAcceptsRow(self, ligne, parent):
        modele = self.sourceModel()
        matricule = modele.item(ligne, 0).text().lower()
        nom = modele.item(ligne, 1).text().lower()
        prenom = modele.item(ligne, 2).text().lower()
        classe = modele.item(ligne, 3).text()

        if self.classe != "Toutes" and classe != self.classe:
            return False
        if self.texte and self.texte not in f"{matricule} {nom} {prenom}":
            return False
        return True


class EtudiantsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.etudiants = [dict(e) for e in ETUDIANTS_FICTIFS]

        # 1) Barre du haut : recherche + filtre par classe
        self.recherche = QLineEdit()
        self.recherche.setPlaceholderText("Rechercher (matricule, nom, prénom)...")
        self.filtre_classe = QComboBox()

        barre = QHBoxLayout()
        barre.addWidget(self.recherche)
        barre.addWidget(QLabel("Classe :"))
        barre.addWidget(self.filtre_classe)

        # 2) Le modèle (les données) et le filtre
        self.modele = QStandardItemModel(0, len(COLONNES))
        self.modele.setHorizontalHeaderLabels(COLONNES)
        self.filtre = FiltreEtudiants()
        self.filtre.setSourceModel(self.modele)

        # 3) Le tableau (l'affichage)
        self.tableau = QTableView()
        self.tableau.setModel(self.filtre)
        self.tableau.setSortingEnabled(True)
        self.tableau.sortByColumn(0, Qt.AscendingOrder)
        self.tableau.verticalHeader().setVisible(False)
        self.tableau.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tableau.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tableau.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        # 4) Tout empiler verticalement
        disposition = QVBoxLayout(self)
        disposition.addLayout(barre)
        disposition.addWidget(self.tableau)

        # 5) Relier la recherche et le filtre au tableau
        self.recherche.textChanged.connect(self.filtre.definir_texte)
        self.filtre_classe.currentTextChanged.connect(self.filtre.definir_classe)

        self.rafraichir()

    def rafraichir(self):
        """Remplit le tableau et la liste des classes à partir de self.etudiants."""
        self.modele.removeRows(0, self.modele.rowCount())
        for e in self.etudiants:
            visage = "✅" if e["a_visage"] else "⚠️"
            valeurs = [e["matricule"], e["nom"], e["prenom"], e["classe"], visage]
            self.modele.appendRow([QStandardItem(v) for v in valeurs])

        classe_actuelle = self.filtre_classe.currentText()
        classes = sorted({e["classe"] for e in self.etudiants})
        self.filtre_classe.blockSignals(True)
        self.filtre_classe.clear()
        self.filtre_classe.addItems(["Toutes"] + classes)
        if classe_actuelle in classes:
            self.filtre_classe.setCurrentText(classe_actuelle)
        self.filtre_classe.blockSignals(False)
        self.filtre.definir_classe(self.filtre_classe.currentText())