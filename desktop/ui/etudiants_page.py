import logging

from PySide6.QtCore import QSortFilterProxyModel, Qt
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from services import etudiants as service

logger = logging.getLogger(__name__)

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


class EtudiantDialog(QDialog):
    """Petite fenêtre pour ajouter ou modifier un étudiant."""

    def __init__(self, parent, classes, matricules_existants, etudiant=None):
        super().__init__(parent)
        self.setWindowTitle("Modifier l'étudiant" if etudiant else "Ajouter un étudiant")
        self.matricules_existants = matricules_existants

        # 1) Les champs du formulaire
        self.champ_matricule = QLineEdit()
        self.champ_nom = QLineEdit()
        self.champ_prenom = QLineEdit()
        self.champ_classe = QComboBox()
        for classe in classes:
            # texte affiché = nom de la classe ; donnée cachée = son id
            self.champ_classe.addItem(classe["nom"], classe["id"])

        # 2) En modification : pré-remplir avec les valeurs actuelles
        if etudiant:
            self.champ_matricule.setText(etudiant["matricule"])
            self.champ_nom.setText(etudiant["nom"])
            self.champ_prenom.setText(etudiant["prenom"])
            position = self.champ_classe.findData(etudiant["classe_id"])
            self.champ_classe.setCurrentIndex(position)

        formulaire = QFormLayout()
        formulaire.addRow("Matricule :", self.champ_matricule)
        formulaire.addRow("Nom :", self.champ_nom)
        formulaire.addRow("Prénom :", self.champ_prenom)
        formulaire.addRow("Classe :", self.champ_classe)

        # 3) Les boutons OK / Annuler
        boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        boutons.accepted.connect(self.valider)
        boutons.rejected.connect(self.reject)

        disposition = QVBoxLayout(self)
        disposition.addLayout(formulaire)
        disposition.addWidget(boutons)

    def valeurs(self):
        return {
            "matricule": self.champ_matricule.text().strip(),
            "nom": self.champ_nom.text().strip(),
            "prenom": self.champ_prenom.text().strip(),
            "classe_id": self.champ_classe.currentData(),
        }

    def valider(self):
        v = self.valeurs()
        # Règle 1 : aucun champ vide
        if not all(v.values()):
            QMessageBox.warning(self, "Champs manquants", "Tous les champs sont obligatoires.")
            return
        # Règle 2 : matricule unique
        if v["matricule"] in self.matricules_existants:
            QMessageBox.warning(
                self, "Matricule en double", f"Le matricule {v['matricule']} existe déjà."
            )
            return
        self.accept()


class EtudiantsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.etudiants = []
        self.classes = []

        # 1) Barre du haut : recherche + filtre par classe + boutons
        self.recherche = QLineEdit()
        self.recherche.setPlaceholderText("Rechercher (matricule, nom, prénom)...")
        self.filtre_classe = QComboBox()
        self.bouton_ajouter = QPushButton("Ajouter")
        self.bouton_modifier = QPushButton("Modifier")
        self.bouton_supprimer = QPushButton("Supprimer")

        barre = QHBoxLayout()
        barre.addWidget(self.recherche)
        barre.addWidget(QLabel("Classe :"))
        barre.addWidget(self.filtre_classe)
        barre.addWidget(self.bouton_ajouter)
        barre.addWidget(self.bouton_modifier)
        barre.addWidget(self.bouton_supprimer)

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

        # 5) Relier les signaux aux fonctions
        self.recherche.textChanged.connect(self.filtre.definir_texte)
        self.filtre_classe.currentTextChanged.connect(self.filtre.definir_classe)
        self.bouton_ajouter.clicked.connect(self.ajouter)
        self.bouton_modifier.clicked.connect(self.modifier)
        self.bouton_supprimer.clicked.connect(self.supprimer)
        self.tableau.doubleClicked.connect(self.modifier)

        self.rafraichir()

    def rafraichir(self):
        """Recharge les étudiants et les classes depuis la base, puis remplit le tableau."""
        try:
            self.etudiants = service.lister_etudiants()
            self.classes = service.lister_classes()
        except Exception as erreur:
            logger.error("Lecture des étudiants impossible : %s", erreur)
            QMessageBox.critical(self, "Base de données", "Impossible de lire les étudiants.")
            self.etudiants, self.classes = [], []

        self.modele.removeRows(0, self.modele.rowCount())
        for e in self.etudiants:
            visage = "✅" if e["a_visage"] else "⚠️"
            valeurs = [e["matricule"], e["nom"], e["prenom"], e["classe"], visage]
            self.modele.appendRow([QStandardItem(v) for v in valeurs])

        classe_actuelle = self.filtre_classe.currentText()
        noms_classes = [c["nom"] for c in self.classes]
        self.filtre_classe.blockSignals(True)
        self.filtre_classe.clear()
        self.filtre_classe.addItems(["Toutes"] + noms_classes)
        if classe_actuelle in noms_classes:
            self.filtre_classe.setCurrentText(classe_actuelle)
        self.filtre_classe.blockSignals(False)
        self.filtre.definir_classe(self.filtre_classe.currentText())

    def etudiant_selectionne(self):
        """Renvoie le dictionnaire de l'étudiant sélectionné, ou None."""
        selection = self.tableau.selectionModel().selectedRows()
        if not selection:
            QMessageBox.information(self, "Aucune sélection", "Sélectionnez d'abord un étudiant.")
            return None
        index_source = self.filtre.mapToSource(selection[0])
        matricule = self.modele.item(index_source.row(), 0).text()
        for e in self.etudiants:
            if e["matricule"] == matricule:
                return e
        return None

    def enregistrer(self, action, *arguments):
        """Lance une action du service et affiche un message clair en cas d'erreur."""
        try:
            action(*arguments)
        except service.MatriculeEnDouble as erreur:
            QMessageBox.warning(self, "Matricule en double", f"Le matricule {erreur} existe déjà.")
        except Exception as erreur:
            logger.error("Erreur base de données : %s", erreur)
            QMessageBox.critical(self, "Base de données", "L'opération a échoué.")
        self.rafraichir()

    def ajouter(self):
        if not self.classes:
            QMessageBox.warning(self, "Aucune classe", "Aucune classe n'existe dans la base.")
            return
        matricules = {e["matricule"] for e in self.etudiants}
        dialogue = EtudiantDialog(self, self.classes, matricules)
        if dialogue.exec() == QDialog.Accepted:
            v = dialogue.valeurs()
            self.enregistrer(
                service.ajouter_etudiant, v["matricule"], v["nom"], v["prenom"], v["classe_id"]
            )

    def modifier(self):
        etudiant = self.etudiant_selectionne()
        if etudiant is None:
            return
        # Tous les matricules SAUF le sien (il peut garder son propre matricule)
        matricules = {e["matricule"] for e in self.etudiants if e["id"] != etudiant["id"]}
        dialogue = EtudiantDialog(self, self.classes, matricules, etudiant)
        if dialogue.exec() == QDialog.Accepted:
            v = dialogue.valeurs()
            self.enregistrer(
                service.modifier_etudiant,
                etudiant["id"], v["matricule"], v["nom"], v["prenom"], v["classe_id"],
            )

    def supprimer(self):
        etudiant = self.etudiant_selectionne()
        if etudiant is None:
            return
        reponse = QMessageBox.question(
            self,
            "Confirmer la suppression",
            f"Supprimer {etudiant['prenom']} {etudiant['nom']} ({etudiant['matricule']}) ?",
        )
        if reponse == QMessageBox.Yes:
            self.enregistrer(service.supprimer_etudiant, etudiant["id"])