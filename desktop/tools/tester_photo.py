import sys

from services.recognition import PhotoRefusee, lire_image, visage_de_reference

chemin = sys.argv[1]
print("Analyse de :", chemin)

try:
    image = lire_image(chemin)
    visage = visage_de_reference(image)
    print("Photo ACCEPTEE")
    print("Score du visage :", round(float(visage.det_score), 2))
    print("Cadre du visage (x1, y1, x2, y2) :", visage.bbox.astype(int).tolist())
    print("Taille de l'empreinte :", len(visage.normed_embedding), "nombres")
    print("Les 5 premiers nombres :", [round(float(x), 3) for x in visage.normed_embedding[:5]])
except PhotoRefusee as motif:
    print("Photo REFUSEE :", motif)