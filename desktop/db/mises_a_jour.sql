-- Mises à jour des tables déjà créées (create_all ne modifie pas une table existante).
-- Chaque commande peut être relancée sans risque : IF NOT EXISTS.

-- Message affiché dans l'écran Séances quand statut = 'erreur' (KAN-32 / KAN-34)
ALTER TABLE seances ADD COLUMN IF NOT EXISTS erreur TEXT;

-- Seuls ces 4 statuts sont autorisés pour une séance (KAN-32)
ALTER TABLE seances DROP CONSTRAINT IF EXISTS ck_seances_statut;
ALTER TABLE seances ADD CONSTRAINT ck_seances_statut
    CHECK (statut IN ('en_attente', 'en_cours', 'traitee', 'erreur'));