from dataclasses import dataclass

import numpy as np

from config import load_settings
from services import etudiants
from services.recognition import MoteurVisage


@dataclass
class ResultatSeance:
    presents: dict  # {etudiant_id: similarite}
    absents: list   # [etudiant_id, ...]
    inconnus: int   # nombre de visages non reconnus


def attribuer(F, E, ids, seuil):
    """Attribue chaque visage à un étudiant, au plus une fois chacun.

    F   : visages de la photo, une ligne de 512 nombres par visage
    E   : empreintes de la classe, une ligne de 512 nombres par empreinte
    ids : pour chaque ligne de E, l'id de l'étudiant
    Renvoie {etudiant_id: similarite}
    """
    S = F @ E.T
    etu = np.unique(ids)
    M = np.stack([S[:, ids == e].max(axis=1) for e in etu], axis=1)  # visages x etudiants
    paires = sorted(
        ((M[v, k], v, k) for v in range(M.shape[0]) for k in range(M.shape[1])),
        reverse=True,
    )
    pris_v, pris_e, res = set(), set(), {}
    for sim, v, k in paires:
        if sim < seuil:
            break
        if v not in pris_v and k not in pris_e:
            pris_v.add(v)
            pris_e.add(k)
            res[int(etu[k])] = float(sim)
    return res


def analyser_seance(classe_id, images, seuil=None):
    """Analyse une ou plusieurs photos d'une classe : présents, absents, inconnus."""
    if seuil is None:
        seuil = load_settings().seuil_similarite

    # 1) Les étudiants de la classe et leurs empreintes
    ids_classe = [e["id"] for e in etudiants.lister_etudiants() if e["classe_id"] == classe_id]
    ids_empreintes, vecteurs = etudiants.embeddings_de_classe(classe_id)
    E = np.array(vecteurs, dtype=np.float32)
    ids = np.array(ids_empreintes)

    presents, inconnus = {}, 0

    # 2) Chaque photo : détecter les visages, puis les attribuer
    for image in images:
        visages = MoteurVisage.get().detecter(image)
        if not visages:
            continue
        if len(vecteurs) == 0:
            inconnus += len(visages)
            continue
        F = np.array([v.normed_embedding for v in visages], dtype=np.float32)
        reconnus = attribuer(F, E, ids, seuil)
        inconnus += len(visages) - len(reconnus)
        # Plusieurs photos : un étudiant est présent s'il est reconnu sur au moins une
        for etudiant_id, sim in reconnus.items():
            presents[etudiant_id] = max(sim, presents.get(etudiant_id, 0.0))

    # 3) Les absents : ceux de la classe qui n'ont été reconnus sur aucune photo
    absents = [i for i in ids_classe if i not in presents]
    return ResultatSeance(presents=presents, absents=absents, inconnus=inconnus)