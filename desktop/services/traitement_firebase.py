import logging
from datetime import datetime

import cv2
import numpy as np
from firebase_admin import firestore

from services import etudiants
from services.attendance import analyser_seance
from services.firebase_sync import connecter
from services.traitement_seance import enregistrer_erreur, enregistrer_resultat

logger = logging.getLogger(__name__)


@firestore.transactional
def _reserver(transaction, ref):
    """Passe la séance à "en_cours". Renvoie None si elle est déjà prise."""
    document = ref.get(transaction=transaction)
    if not document.exists or document.get("statut") != "en_attente":
        return None
    transaction.update(ref, {"statut": "en_cours"})
    return document.to_dict()


def _lire_infos(donnees):
    """Transforme les données de Firestore pour PostgreSQL."""
    date = donnees.get("creeLe")
    if date is None:
        date = datetime.now()
    else:
        date = date.astimezone().replace(tzinfo=None)  # heure du PC
    return {
        "prof_id": int(donnees["profId"]),
        "classe_id": int(donnees["classeId"]),
        "matiere_id": int(donnees["matiereId"]),
        "date": date,
    }


def _lire_photos(ref):
    """Lit les photos de la séance et les transforme en images OpenCV."""
    images = []
    for photo in ref.collection("photos").stream():
        octets = np.frombuffer(photo.get("image"), dtype=np.uint8)
        image = cv2.imdecode(octets, cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("Une photo est illisible")
        images.append(image)
    if not images:
        raise ValueError("La séance ne contient aucune photo")
    return images


def traiter_seance(db, seance_id):
    """Traite une séance du début à la fin. Renvoie son statut final."""
    ref = db.collection("seances").document(seance_id)
    donnees = _reserver(db.transaction(), ref)
    if donnees is None:
        return "ignoree"

    infos = None
    try:
        infos = _lire_infos(donnees)
        resultat = analyser_seance(infos["classe_id"], _lire_photos(ref))
        enregistrer_resultat(seance_id, infos, resultat)

        noms = {e["id"]: f"{e['prenom']} {e['nom']}" for e in etudiants.lister_etudiants()}
        ref.update({
            "statut": "traitee",
            "resultat": {
                "nbPresents": len(resultat.presents),
                "nbAbsents": len(resultat.absents),
                "absents": [noms[i] for i in resultat.absents],
                "nonReconnus": resultat.inconnus,
            },
        })
    except Exception as erreur:
        logger.exception("Échec du traitement de la séance %s", seance_id)
        if infos is not None:
            try:
                enregistrer_erreur(seance_id, infos, str(erreur))
            except Exception:
                logger.exception("Erreur non enregistrée dans PostgreSQL")
        ref.update({"statut": "erreur", "erreur": str(erreur)})
        return "erreur"

    # Le résultat est enregistré : les photos ne servent plus
    for photo in ref.collection("photos").stream():
        photo.reference.delete()
    return "traitee"


def traiter_en_attente(db):
    """Traite toutes les séances qui attendent."""
    filtre = firestore.firestore.FieldFilter("statut", "==", "en_attente")
    for document in list(db.collection("seances").where(filter=filtre).stream()):
        print(f"{document.id} : {traiter_seance(db, document.id)}")


if __name__ == "__main__":
    traiter_en_attente(connecter())