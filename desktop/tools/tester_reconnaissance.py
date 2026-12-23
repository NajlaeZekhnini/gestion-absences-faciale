import sys

from services import etudiants
from services.attendance import analyser_seance
from services.recognition import lire_image

# Sans arguments : on affiche les classes, pour connaître leur numéro (id)
if len(sys.argv) < 3:
    print("Utilisation : python -m tools.tester_reconnaissance <classe_id> <photo1> [photo2 ...]")
    print("\nClasses disponibles :")
    for classe in etudiants.lister_classes():
        print(f"  id {classe['id']} : {classe['nom']}")
    sys.exit(1)

classe_id = int(sys.argv[1])
chemins = sys.argv[2:]

images = [lire_image(chemin) for chemin in chemins]
noms = {e["id"]: f"{e['prenom']} {e['nom']} ({e['matricule']})" for e in etudiants.lister_etudiants()}

print(f"Analyse de {len(images)} photo(s) pour la classe {classe_id}...")
resultat = analyser_seance(classe_id, images)

print(f"\nPRESENTS ({len(resultat.presents)}) :")
for etudiant_id, similarite in sorted(resultat.presents.items(), key=lambda p: -p[1]):
    print(f"  - {noms[etudiant_id]}  ->  similarité {similarite:.2f}")

print(f"\nABSENTS ({len(resultat.absents)}) :")
for etudiant_id in resultat.absents:
    print(f"  - {noms[etudiant_id]}")

print(f"\nVisages inconnus : {resultat.inconnus}")