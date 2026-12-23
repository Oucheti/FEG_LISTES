"""Calcul des modules d'examen (7 modules + « Ajout de l'unité »)."""
from dataclasses import dataclass
from typing import Dict, List

import pandas as pd

import config
from .compensation_service import EvalEtudiant
from .models import ModuleInfo, Student
from .modules_service import modules_de_la_periode, modules_du_semestre

NORMAL = "Normal"
AJOUT = "Ajout de l'unité"


def ordre_de_priorite(student: Student, ev: EvalEtudiant, catalog, periode: str) -> List[ModuleInfo]:
    """Modules non validés de la période, dans l'ordre de priorité.

    Niveau par niveau (S1, S3, S5 ou S2, S4, S6) :
      1. S1 / S2 : tous les modules non validés (ils restent à passer) ;
      2. niveau suivant : d'abord les modules ÉQUIVALENTS à ceux validés au niveau précédent
         (même position : EC13E validé -> EC33E, EC16E validé -> EC36E...), puis les autres
         modules non validés du niveau, dans l'ordre (pour compléter les 7 modules).
    """
    ordre: List[ModuleInfo] = []
    precedent = None
    for sem in config.PERIODES[periode]:
        mods = modules_du_semestre(student, catalog, sem)
        non_valides = [m for m in mods if not ev.valide(m.code)]
        if precedent is None:
            classes = non_valides
        else:
            valides_avant = {p.ordre for p in precedent if ev.valide(p.code)}
            classes = ([m for m in non_valides if m.ordre in valides_avant]
                       + [m for m in non_valides if m.ordre not in valides_avant])
        ordre.extend(classes)
        precedent = mods
    return ordre


def modules_a_passer(student: Student, ev: EvalEtudiant, catalog, periode: str):
    """Retourne (modules normaux, modules d'ajout de l'unité, nb de modules non validés)."""
    non_valides = ordre_de_priorite(student, ev, catalog, periode)
    normaux = non_valides[:config.NB_MODULES]
    reste = non_valides[config.NB_MODULES:]
    ajout = reste if 1 <= len(reste) <= config.AJOUT_UNITE_MAX else []
    return normaux, ajout, len(non_valides)


@dataclass
class PlanningResult:
    periode: str
    par_etudiant: pd.DataFrame
    detail: pd.DataFrame
    par_module: pd.DataFrame

    @property
    def ajout_unite(self) -> pd.DataFrame:
        return self.detail[self.detail["Type"] == AJOUT]


def calculer_planning(students: List[Student], evals: Dict[str, EvalEtudiant],
                      catalog, periode: str) -> PlanningResult:
    sems = config.PERIODES[periode]
    lignes_etu, lignes_det = [], []
    for s in students:
        normaux, ajout, nb_nv = modules_a_passer(s, evals[s.code], catalog, periode)
        tous = [(m, NORMAL) for m in normaux] + [(m, AJOUT) for m in ajout]
        for m, typ in tous:
            lignes_det.append({"Code étudiant": s.code, "Nom et prénom": s.nom,
                               "Filière": s.filiere, "Période": periode,
                               "Semestre": m.semestre, "Code module": m.code,
                               "Intitulé": m.nom, "Type": typ})
        ligne = {"Code étudiant": s.code, "Nom et prénom": s.nom, "Filière": s.filiere,
                 "Nb modules": len(tous)}
        for sem in sems:
            ligne[sem] = ", ".join(m.code for m, t in tous if m.semestre == sem and t == NORMAL)
        ligne["Ajout de l'unité"] = ", ".join(m.code for m in ajout)
        if s.suffixe is None and s.tronc is not None and len(tous) < config.NB_MODULES:
            remarque = "Parcours S5/S6 à choisir (modules de spécialité à ajouter)"
        elif not tous:
            remarque = "Aucun module à passer"
        else:
            remarque = ""
        ligne["Remarque"] = remarque
        lignes_etu.append(ligne)
    cols_det = ["Code étudiant", "Nom et prénom", "Filière", "Période", "Semestre",
                "Code module", "Intitulé", "Type"]
    detail = pd.DataFrame(lignes_det, columns=cols_det)
    par_etudiant = pd.DataFrame(lignes_etu)
    if detail.empty:
        par_module = pd.DataFrame(columns=["Semestre", "Code module", "Intitulé", "Effectif",
                                           "dont ajout de l'unité"])
    else:
        g = detail.groupby(["Semestre", "Code module", "Intitulé"], sort=True)
        par_module = g.agg(Effectif=("Code étudiant", "count"),
                           **{"dont ajout de l'unité": ("Type", lambda x: int((x == AJOUT).sum()))}
                           ).reset_index()
    return PlanningResult(periode, par_etudiant, detail, par_module)
