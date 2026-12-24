from insightface.app import FaceAnalysis

print("Chargement du modèle InsightFace...")
print("(Au premier lancement, il télécharge environ 300 Mo : patience.)")

app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
app.prepare(ctx_id=-1, det_size=(640, 640))

print("InsightFace est prêt !")