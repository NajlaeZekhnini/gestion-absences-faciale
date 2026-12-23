import numpy as np

from services.attendance import attribuer


def normaliser(v):
    """Ramène un vecteur à une longueur de 1, comme les empreintes d'InsightFace."""
    return v / np.linalg.norm(v)


def empreintes_de_test():
    """3 étudiants (ids 10, 20, 30) avec une empreinte chacun, plus 2 pour l'étudiant 20."""
    generateur = np.random.default_rng(0)
    base = {i: normaliser(generateur.normal(size=512)) for i in (10, 20, 30)}
    E = np.array([base[10], base[20], base[20], base[30]], dtype=np.float32)
    ids = np.array([10, 20, 20, 30])
    return base, E, ids, generateur


def test_reconnait_les_bons_etudiants():
    base, E, ids, gen = empreintes_de_test()
    # 2 visages sur la photo : l'étudiant 10 et l'étudiant 30, un peu « bruités »
    F = np.array([
        normaliser(base[10] + 0.3 * gen.normal(size=512) / np.sqrt(512)),
        normaliser(base[30] + 0.3 * gen.normal(size=512) / np.sqrt(512)),
    ], dtype=np.float32)
    res = attribuer(F, E, ids, seuil=0.45)
    assert set(res) == {10, 30}


def test_inconnu_sous_le_seuil():
    base, E, ids, gen = empreintes_de_test()
    # un visage qui ne ressemble à personne
    F = np.array([normaliser(gen.normal(size=512))], dtype=np.float32)
    assert attribuer(F, E, ids, seuil=0.45) == {}


def test_aucun_etudiant_attribue_deux_fois():
    base, E, ids, gen = empreintes_de_test()
    # 2 visages qui ressemblent TOUS LES DEUX à l'étudiant 20
    F = np.array([
        normaliser(base[20] + 0.1 * gen.normal(size=512) / np.sqrt(512)),
        normaliser(base[20] + 0.2 * gen.normal(size=512) / np.sqrt(512)),
    ], dtype=np.float32)
    res = attribuer(F, E, ids, seuil=0.45)
    assert list(res) == [20]          # l'étudiant 20 n'apparaît qu'une seule fois
    assert len(res) == 1              # le 2e visage reste inconnu