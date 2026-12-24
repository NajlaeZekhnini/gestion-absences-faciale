import firebase_admin
from firebase_admin import credentials, firestore

from config import load_settings

# Se connecter à Firebase avec la clé secrète
cle = credentials.Certificate(load_settings().firebase_credentials)
firebase_admin.initialize_app(cle)

# Lire et afficher tous les profs
for doc in firestore.client().collection("profs").stream():
    print(doc.id, doc.to_dict())