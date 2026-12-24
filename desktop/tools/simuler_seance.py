"""Imite le téléphone : envoie des photos et crée une séance en attente.

Utilisation : python -m tools.simuler_seance <classe_id> <photo1> [photo2 ...]
"""
import sys

import cv2
from firebase_admin import firestore

from services.firebase_sync import connecter
from services.recognition import lire_image

TAILLE_MAX = 900 * 1024  # la même limite que dans firestore.rules


def compresser(image):
    """Réduit la photo jusqu'à ce qu'elle passe sous la limite."""
    cote = max(image.shape[:2])
    if cote > 1920:
        image = cv2.resize(image, None, fx=1920 / cote, fy=1920 / cote,
                           interpolation=cv2.INTER_AREA)
    for qualite in (90, 80, 70, 60, 50, 40):
        _, jpeg = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, qualite])
        if len(jpeg) < TAILLE_MAX:
            return jpeg.tobytes()
    raise ValueError("Photo trop lourde, même compressée")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    photos = [compresser(lire_image(chemin)) for chemin in sys.argv[2:]]
    ref = connecter().collection("seances").document()

    # 1) Les photos d'abord, 2) la séance ensuite
    for numero, octets in enumerate(photos, start=1):
        ref.collection("photos").document(str(numero)).set({"image": octets})
    ref.set({
        "profId": "1",
        "classeId": sys.argv[1],
        "matiereId": "1",
        "statut": "en_attente",
        "creeLe": firestore.SERVER_TIMESTAMP,
    })
    print(f"Séance envoyée : {ref.id} ({len(photos)} photo(s))")