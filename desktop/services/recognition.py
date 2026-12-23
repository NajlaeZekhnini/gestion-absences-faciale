import cv2
import numpy as np
from insightface.app import FaceAnalysis

from services import etudiants

SCORE_MINIMUM = 0.6


class PhotoRefusee(Exception):
    """Levée quand une photo de référence ne peut pas servir à l'enrôlement."""


class MoteurVisage:
    """Le moteur InsightFace, chargé une seule fois pour toute l'application."""

    _instance = None

    @classmethod
    def get(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self.app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
        self.app.prepare(ctx_id=-1, det_size=(640, 640))

    def detecter(self, image_bgr):
        """Liste des visages trouvés : chacun a .bbox, .det_score, .normed_embedding"""
        return self.app.get(image_bgr)


def lire_image(chemin):
    """Lit une image, même si son chemin contient des accents (Windows)."""
    donnees = np.fromfile(chemin, dtype=np.uint8)
    image = cv2.imdecode(donnees, cv2.IMREAD_COLOR)
    if image is None:
        raise PhotoRefusee("fichier illisible (ce n'est pas une image)")
    return image


def visage_de_reference(image_bgr):
    """Vérifie la photo : exactement 1 visage, avec un score d'au moins 0,6."""
    visages = MoteurVisage.get().detecter(image_bgr)
    if len(visages) == 0:
        raise PhotoRefusee("aucun visage détecté")
    if len(visages) > 1:
        raise PhotoRefusee(f"{len(visages)} visages détectés (il en faut un seul)")
    visage = visages[0]
    if visage.det_score < SCORE_MINIMUM:
        raise PhotoRefusee(f"visage peu net (score {visage.det_score:.2f}, minimum {SCORE_MINIMUM})")
    return visage


def enroler(etudiant_id, chemins):
    """Analyse chaque photo, enregistre les empreintes des photos acceptées.

    Renvoie (acceptees, refusees) :
    acceptees = [chemin, ...]   refusees = [(chemin, motif), ...]
    """
    acceptees, refusees, vecteurs = [], [], []
    for chemin in chemins:
        try:
            image = lire_image(chemin)
            visage = visage_de_reference(image)
            vecteurs.append(visage.normed_embedding.tolist())
            acceptees.append(chemin)
        except PhotoRefusee as motif:
            refusees.append((chemin, str(motif)))

    if vecteurs:
        etudiants.ajouter_embeddings(etudiant_id, vecteurs)
    return acceptees, refusees