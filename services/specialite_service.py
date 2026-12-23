"""Étudiants concernés par la spécialité (S5 / S6), par parcours, et liste à informer.

Règle : un étudiant est concerné par S5 (ou S6) dès qu'il doit passer au moins un module
de S5 (ou S6), même s'il lui reste des modules non validés de S1 à S4.
Tant que son parcours n'est pas connu (tronc commun), le nombre de modules de spécialité
est le nombre de places libres dans ses 7 modules ; le détail dépend du parcours choisi.
"""
from dataclasses import replace
from typing import Dict, List

import pandas as pd

import config
from .compensation_service import EvalEtudiant
from .models import Student
from .modules_service import modules_de_la_periode, nom_parcours, parcours_possibles
from .planning_service import modules_a_passer

SEM_PERIODE = {"S5": "Automne", "S6": "Printemps"}
STATUT_INSCRIT = "Inscrit en parcours"
STATUT_CHOIX = "Choix reçu"
STATUT_A_CHOISIR = "À choisir"

COLONNES = ["Code étudiant", "Nom et prénom", "Email", "Tronc commun", "Parcours", "Statut parcours",
            "Parcours possibles", "Semestre", "Nb modules de spécialité", "Modules de spécialité",
            "Modules à passer", "Détail par parcours"]


def statut_parcours(s: Student) -> str:
    if s.suffixe:
        return STATUT_INSCRIT if s.parcours_source == "Inscription" else STATUT_CHOIX
    return STATUT_A_CHOISIR


def _ligne(s: Student, ev: EvalEtudiant, catalog, semestre: str):
    periode = SEM_PERIODE[semestre]
    base = {"Code étudiant": s.code, "Nom et prénom": s.nom, "Email": s.email,
            "Tronc commun": config.TRONCS.get(s.tronc, ""), "Statut parcours": statut_parcours(s),
            "Semestre": semestre, "Détail par parcours": ""}
    if s.suffixe:
        normaux, ajout, _ = modules_a_passer(s, ev, catalog, periode)
        tous = normaux + ajout
        spe = [m for m in tous if m.semestre == semestre]
        if not spe:
            return None
        nom = nom_parcours(s.tronc, s.suffixe)
        base.update({"Parcours": nom, "Parcours possibles": nom,
                     "Nb modules de spécialité": len(spe),
                     "Modules de spécialité": ", ".join(m.code for m in spe),
                     "Modules à passer": ", ".join(m.code for m in tous)})
        return base
    if s.tronc is None:
        return None
    # parcours inconnu : les modules de spécialité ne sont pas encore déterminés
    pool = modules_de_la_periode(s, catalog, periode)
    non_valides = [m for m in pool if not ev.valide(m.code)]
    places = config.NB_MODULES - len(non_valides)
    if places <= 0:
        return None
    detail, effectifs = [], []
    for suf, nom in config.PARCOURS[s.tronc]:
        normaux, ajout, _ = modules_a_passer(replace(s, suffixe=suf), ev, catalog, periode)
        codes = [m.code for m in normaux + ajout if m.semestre == semestre]
        effectifs.append(len(codes))
        detail.append(f"{nom} : {', '.join(codes) or 'modules absents du fichier importé'}")
    places = max(effectifs) if max(effectifs) > 0 else places     # inclut l'ajout de l'unité
    anciens = ", ".join(m.code for m in non_valides)
    base.update({"Parcours": STATUT_A_CHOISIR,
                 "Parcours possibles": " / ".join(parcours_possibles(s.tronc)),
                 "Nb modules de spécialité": places,
                 "Modules de spécialité": f"{places} module(s) selon le parcours",
                 "Modules à passer": (anciens + " + " if anciens else "") + f"{places} module(s) de spécialité",
                 "Détail par parcours": " | ".join(detail)})
    return base


def concernes(students: List[Student], evals: Dict[str, EvalEtudiant], catalog,
              semestre: str) -> pd.DataFrame:
    lignes = [l for l in (_ligne(s, evals[s.code], catalog, semestre) for s in students) if l]
    return pd.DataFrame(lignes, columns=COLONNES)


def par_parcours(d5: pd.DataFrame, d6: pd.DataFrame) -> pd.DataFrame:
    """Liste des étudiants concernés (S5 et/ou S6) triée par tronc commun et parcours."""
    tout = pd.concat([d5, d6], ignore_index=True)
    if tout.empty:
        return tout
    return tout.sort_values(["Tronc commun", "Parcours", "Semestre", "Nom et prénom"],
                            kind="stable").reset_index(drop=True)


def resume_parcours(d5: pd.DataFrame, d6: pd.DataFrame) -> pd.DataFrame:
    tout = pd.concat([d5, d6], ignore_index=True)
    cols = ["Tronc commun", "Parcours", "Effectif S5", "Effectif S6", "Étudiants distincts"]
    if tout.empty:
        return pd.DataFrame(columns=cols)
    g = tout.groupby(["Tronc commun", "Parcours"])
    out = pd.DataFrame({
        "Effectif S5": g["Semestre"].apply(lambda x: int((x == "S5").sum())),
        "Effectif S6": g["Semestre"].apply(lambda x: int((x == "S6").sum())),
        "Étudiants distincts": g["Code étudiant"].nunique()}).reset_index()
    return out[cols]


def a_informer(d5: pd.DataFrame, d6: pd.DataFrame) -> pd.DataFrame:
    """Étudiants concernés dont le parcours n'est pas encore connu (un par étudiant)."""
    tout = pd.concat([d5, d6], ignore_index=True)
    cols = ["Code étudiant", "Nom et prénom", "Email", "Tronc commun", "Parcours possibles",
            "Semestres concernés", "Nb modules de spécialité"]
    tout = tout[tout["Statut parcours"] == STATUT_A_CHOISIR] if len(tout) else tout
    if tout.empty:
        return pd.DataFrame(columns=cols)
    g = tout.groupby("Code étudiant", sort=False)
    out = g.agg({"Nom et prénom": "first", "Email": "first", "Tronc commun": "first",
                 "Parcours possibles": "first",
                 "Semestre": lambda x: ", ".join(sorted(x)),
                 "Nb modules de spécialité": "max"}).reset_index()
    out = out.rename(columns={"Semestre": "Semestres concernés"})
    return out[cols].sort_values(["Tronc commun", "Nom et prénom"]).reset_index(drop=True)
