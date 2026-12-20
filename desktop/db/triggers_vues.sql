-- TRIGGER 1 : refuser une présence si l'étudiant n'est pas dans la classe de la séance
CREATE OR REPLACE FUNCTION verifier_classe_presence() RETURNS trigger AS $$
BEGIN
    IF (SELECT classe_id FROM etudiants WHERE id = NEW.etudiant_id)
       IS DISTINCT FROM
       (SELECT classe_id FROM seances WHERE id = NEW.seance_id) THEN
        RAISE EXCEPTION 'Cet étudiant n''appartient pas à la classe de la séance';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER trg_verifier_classe
BEFORE INSERT OR UPDATE ON presences
FOR EACH ROW EXECUTE FUNCTION verifier_classe_presence();

-- TRIGGER 2 : quand une séance devient "traitee", ajouter les absents automatiquement
CREATE OR REPLACE FUNCTION ajouter_absents() RETURNS trigger AS $$
BEGIN
    INSERT INTO presences (seance_id, etudiant_id, statut)
    SELECT NEW.id, e.id, 'absent'
    FROM etudiants e
    WHERE e.classe_id = NEW.classe_id
    ON CONFLICT (seance_id, etudiant_id) DO NOTHING;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER trg_ajouter_absents
AFTER UPDATE OF statut ON seances
FOR EACH ROW
WHEN (OLD.statut IS DISTINCT FROM NEW.statut AND NEW.statut = 'traitee')
EXECUTE FUNCTION ajouter_absents();

-- VUE 1 : les présences avec les noms au lieu des numéros
CREATE OR REPLACE VIEW v_presences_detail AS
SELECT p.id, s.date, c.nom AS classe, m.nom AS matiere,
       e.matricule, e.nom, e.prenom, p.statut, p.similarite
FROM presences p
JOIN seances s   ON s.id = p.seance_id
JOIN etudiants e ON e.id = p.etudiant_id
JOIN classes c   ON c.id = s.classe_id
JOIN matieres m  ON m.id = s.matiere_id;

-- VUE 2 : le nombre d'absences de chaque étudiant
CREATE OR REPLACE VIEW v_absences_par_etudiant AS
SELECT e.id AS etudiant_id, e.matricule, e.nom, e.prenom, c.nom AS classe,
       COUNT(p.id) AS nb_seances,
       COUNT(p.id) FILTER (WHERE p.statut = 'absent') AS nb_absences
FROM etudiants e
JOIN classes c ON c.id = e.classe_id
LEFT JOIN presences p ON p.etudiant_id = e.id
GROUP BY e.id, e.matricule, e.nom, e.prenom, c.nom;