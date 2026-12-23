import logging
from pathlib import Path

import cv2
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from services import etudiants as service
from services import recognition

logger = logging.getLogger(__name__)


class TravailEnrolement(QThread):
    """Fait le calcul InsightFace en arrière-plan, pour ne pas figer la fenêtre."""

    termine = Signal(list, list, object)  # acceptees, refusees, aperçu (image ou None)
    echec = Signal(str)

    def __init__(self, etudiant_id, chemins):
        super().__init__()
        self.etudiant_id = etudiant_id
        self.chemins = chemins

    def run(self):
        try:
            acceptees, refusees = recognition.enroler(self.etudiant_id, self.chemins)
            apercu = None
            if acceptees:
                # Aperçu : la dernière photo acceptée, avec le visage encadré en vert
                image = recognition.lire_image(acceptees[-1])
                visage = recognition.visage_de_reference(image)
                x1, y1, x2, y2 = visage.bbox.astype(int)
                cv2.rectangle(image, (x1, y1), (x2, y2), (0, 200, 0), 4)
                apercu = image
            self.termine.emit(acceptees, refusees, apercu)
        except Exception as erreur:
            self.echec.emit(str(erreur))


class EnrolementPage(QWidget):
    def __init__(self):
        super().__init__()
        self.travail = None

        # 1) Les éléments de la page
        self.choix_etudiant = QComboBox()
        self.nb_empreintes = QLabel("")
        self.bouton_ajouter = QPushButton("Ajouter des photos")
        self.bouton_supprimer = QPushButton("Supprimer l'enrôlement")
        self.etat = QLabel("Choisissez un étudiant, puis ajoutez 2 à 5 photos de lui seul.")
        self.apercu = QLabel("Aperçu de la photo")
        self.apercu.setAlignment(Qt.AlignCenter)
        self.apercu.setMinimumSize(400, 300)
        self.apercu.setStyleSheet("border: 1px solid #cccccc;")
        self.resultats = QListWidget()
        self.resultats.setWordWrap(True)

        # 2) La disposition
        haut = QHBoxLayout()
        haut.addWidget(QLabel("Étudiant :"))
        haut.addWidget(self.choix_etudiant, 1)
        haut.addWidget(self.nb_empreintes)

        boutons = QHBoxLayout()
        boutons.addWidget(self.bouton_ajouter)
        boutons.addWidget(self.bouton_supprimer)
        boutons.addStretch()

        bas = QHBoxLayout()
        bas.addWidget(self.apercu, 2)
        bas.addWidget(self.resultats, 1)

        disposition = QVBoxLayout(self)
        disposition.addLayout(haut)
        disposition.addLayout(boutons)
        disposition.addWidget(self.etat)
        disposition.addLayout(bas)

        # 3) Relier les signaux aux fonctions
        self.choix_etudiant.currentIndexChanged.connect(self.afficher_nb_empreintes)
        self.bouton_ajouter.clicked.connect(self.ajouter_photos)
        self.bouton_supprimer.clicked.connect(self.supprimer_enrolement)

        self.rafraichir()

    def rafraichir(self):
        """Recharge la liste des étudiants depuis la base."""
        id_actuel = self.choix_etudiant.currentData()
        self.choix_etudiant.blockSignals(True)
        self.choix_etudiant.clear()
        try:
            for e in service.lister_etudiants():
                texte = f"{e['matricule']} — {e['prenom']} {e['nom']}"
                self.choix_etudiant.addItem(texte, e["id"])
        except Exception as erreur:
            logger.error("Lecture des étudiants impossible : %s", erreur)
        position = self.choix_etudiant.findData(id_actuel)
        if position >= 0:
            self.choix_etudiant.setCurrentIndex(position)
        self.choix_etudiant.blockSignals(False)
        self.afficher_nb_empreintes()

    def afficher_nb_empreintes(self):
        etudiant_id = self.choix_etudiant.currentData()
        if etudiant_id is None:
            self.nb_empreintes.setText("")
            return
        nombre = service.compter_embeddings(etudiant_id)
        self.nb_empreintes.setText(f"Empreintes enregistrées : {nombre}")

    def activer_boutons(self, actif):
        self.bouton_ajouter.setEnabled(actif)
        self.bouton_supprimer.setEnabled(actif)
        self.choix_etudiant.setEnabled(actif)

    def ajouter_photos(self):
        etudiant_id = self.choix_etudiant.currentData()
        if etudiant_id is None:
            QMessageBox.information(self, "Aucun étudiant", "Choisissez d'abord un étudiant.")
            return

        chemins, _ = QFileDialog.getOpenFileNames(
            self, "Choisir 2 à 5 photos", "", "Images (*.jpg *.jpeg *.png)"
        )
        if not chemins:
            return  # l'utilisateur a cliqué sur Annuler
        if not 2 <= len(chemins) <= 5:
            QMessageBox.warning(self, "Nombre de photos", "Choisissez entre 2 et 5 photos.")
            return

        self.activer_boutons(False)
        self.resultats.clear()
        self.etat.setText("Analyse en cours... (la première fois, le modèle met quelques secondes à charger)")

        self.travail = TravailEnrolement(etudiant_id, chemins)
        self.travail.termine.connect(self.analyse_terminee)
        self.travail.echec.connect(self.analyse_echouee)
        self.travail.start()

    def analyse_terminee(self, acceptees, refusees, apercu):
        for chemin in acceptees:
            self.resultats.addItem(f"✓ {Path(chemin).name} : acceptée")
        for chemin, motif in refusees:
            self.resultats.addItem(f"✗ {Path(chemin).name} : {motif}")
        if apercu is not None:
            self.afficher_apercu(apercu)
        self.etat.setText(f"{len(acceptees)} photo(s) acceptée(s), {len(refusees)} refusée(s).")
        self.activer_boutons(True)
        self.afficher_nb_empreintes()

    def analyse_echouee(self, message):
        logger.error("Enrôlement impossible : %s", message)
        QMessageBox.critical(self, "Enrôlement", f"L'analyse a échoué : {message}")
        self.etat.setText("L'analyse a échoué.")
        self.activer_boutons(True)

    def afficher_apercu(self, image_bgr):
        """Affiche une image OpenCV (BGR) dans le cadre d'aperçu."""
        image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        hauteur, largeur, _ = image_rgb.shape
        qimage = QImage(image_rgb.data, largeur, hauteur, 3 * largeur, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qimage)
        self.apercu.setPixmap(
            pixmap.scaled(self.apercu.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )

    def supprimer_enrolement(self):
        etudiant_id = self.choix_etudiant.currentData()
        if etudiant_id is None:
            return
        reponse = QMessageBox.question(
            self,
            "Supprimer l'enrôlement",
            f"Supprimer toutes les empreintes de {self.choix_etudiant.currentText()} ?",
        )
        if reponse == QMessageBox.Yes:
            nombre = service.supprimer_embeddings(etudiant_id)
            self.etat.setText(f"{nombre} empreinte(s) supprimée(s).")
            self.resultats.clear()
            self.apercu.clear()
            self.apercu.setText("Aperçu de la photo")
            self.afficher_nb_empreintes()