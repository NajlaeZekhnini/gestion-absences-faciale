from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMainWindow,
    QStackedWidget,
    QWidget,
)

from services import etudiants as service
from services.ecoute_seances import EcouteSeances
from ui.enrolement_page import EnrolementPage
from ui.etudiants_page import EtudiantsPage
from ui.seances_page import SeancesPage


class MainWindow(QMainWindow):
    def __init__(self, settings):
        super().__init__()
        self.settings = settings
        self.setWindowTitle("Suivi des présences")
        self.resize(1000, 650)

        # 1) Le menu à gauche
        self.menu = QListWidget()
        self.menu.addItems(["Étudiants", "Enrôlement", "Séances"])
        self.menu.setFixedWidth(180)

        # 2) Les pages à droite (une seule visible à la fois)
        self.pages = QStackedWidget()
        self.pages.addWidget(EtudiantsPage())
        self.pages.addWidget(EnrolementPage())
        self.page_seances = SeancesPage()
        self.pages.addWidget(self.page_seances)

        # 3) Relier le menu aux pages
        self.menu.currentRowChanged.connect(self.changer_page)
        self.menu.setCurrentRow(0)

        # 4) Placer le menu et les pages côte à côte
        centre = QWidget()
        disposition = QHBoxLayout(centre)
        disposition.addWidget(self.menu)
        disposition.addWidget(self.pages)
        self.setCentralWidget(centre)

        # 5) La barre d'état en bas
        if service.base_accessible():
            self.etat_postgres = QLabel("PostgreSQL : connecté ✅")
        else:
            self.etat_postgres = QLabel("PostgreSQL : non connecté ❌")
        self.etat_firebase = QLabel("Firebase : connexion...")
        self.statusBar().addPermanentWidget(self.etat_postgres)
        self.statusBar().addPermanentWidget(self.etat_firebase)

        # 6) Écouter Firebase en arrière-plan
        self.ecoute = EcouteSeances(self)
        self.ecoute.etat_change.connect(self.etat_firebase.setText)
        self.ecoute.start()
        self.ecoute.seance_traitee.connect(self.page_seances.rafraichir)

    def closeEvent(self, evenement):
        """Arrête l'écoute de Firebase quand on ferme la fenêtre."""
        self.ecoute.arreter()
        super().closeEvent(evenement)

    def changer_page(self, numero):
        """Affiche la page choisie et recharge ses données (si elle sait le faire)."""
        self.pages.setCurrentIndex(numero)
        page = self.pages.currentWidget()
        if hasattr(page, "rafraichir"):
            page.rafraichir()

    def _page_provisoire(self, texte):
        etiquette = QLabel(texte)
        etiquette.setAlignment(Qt.AlignCenter)
        return etiquette