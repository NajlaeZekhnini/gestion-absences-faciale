-- Mises à jour des tables déjà créées (create_all ne modifie pas une table existante).
-- Chaque commande peut être relancée sans risque : IF NOT EXISTS.

-- Message affiché dans l'écran Séances quand statut = 'erreur' (KAN-32 / KAN-34)
ALTER TABLE seances ADD COLUMN IF NOT EXISTS erreur TEXT;
