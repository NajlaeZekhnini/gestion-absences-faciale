import logging
import queue

from firebase_admin import firestore
from PySide6.QtCore import QThread, Signal

from services.firebase_sync import connecter, publier_listes
from services.traitement_firebase import traiter_seance

logger = logging.getLogger(__name__)


class EcouteSeances(QThread):
    """Attend les nouvelles séances et les traite, sans bloquer la fenêtre."""

    etat_change = Signal(str)     # texte pour la barre d'état
    seance_traitee = Signal(str)  # id de la séance : servira à l'écran Séances

    def __init__(self, parent=None):
        super().__init__(parent)
        self.file = queue.Queue()  # les séances à traiter, dans l'ordre d'arrivée

    def run(self):
        try:
            db = connecter()
            publier_listes(db)
            filtre = firestore.firestore.FieldFilter("statut", "==", "en_attente")
            ecoute = db.collection("seances").where(filter=filtre).on_snapshot(self._recevoir)
        except Exception:
            logger.exception("Connexion à Firebase impossible")
            self.etat_change.emit("Firebase : non connecté ❌")
            return

        self.etat_change.emit("Firebase : connecté ✅")
        while True:
            seance_id = self.file.get()  # attend la prochaine séance
            if seance_id is None:        # demande d'arrêt
                break
            try:
                statut = traiter_seance(db, seance_id)
                logger.info("Séance %s : %s", seance_id, statut)
                if statut != "ignoree":
                    self.seance_traitee.emit(seance_id)
            except Exception:
                logger.exception("Séance %s non traitée", seance_id)
        ecoute.unsubscribe()

    def _recevoir(self, documents, changements, date):
        """Appelée par Firebase à chaque changement."""
        for changement in changements:
            if changement.type.name == "ADDED":
                self.file.put(changement.document.id)

    def arreter(self):
        self.file.put(None)
        self.wait(10000)  # 10 secondes maximum