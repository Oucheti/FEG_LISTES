"""Tableaux de résultats, validation des années, listes CD et ABS."""
from typing import Dict, List

import pandas as pd

import config
from .compensation_service import EvalEtudiant
from .models import Student
from .modules_service import annee_du_semestre


def _f(x):
    return "" if x is None else x


def tableau_resultats(students: List[Student], evals: Dict[str, EvalEtudiant]) -> pd.DataFrame:
    rows = []
    for s in students:
        ev = evals[s.code]
        r = {"Code étudiant": s.code, "Nom et prénom": s.nom, "Filière": s.filiere}
        for sem in config.SEMESTRES:
            r[f"Moy. {sem}"] = _f(ev.semestres[sem].moyenne)
        for sem in config.SEMESTRES:
            r[f"Résultat {sem}"] = ev.semestres[sem].resultat
        for n in (1, 2, 3):
            r[f"Moy. année {n}"] = _f(ev.annees[n].moyenne)
            r[f"Année {n}"] = ev.annees[n].statut
        r["Licence complète"] = "Oui" if ev.diplome else "Non"
        rows.append(r)
    return pd.DataFrame(rows)


def validation_annees(students: List[Student], evals: Dict[str, EvalEtudiant]) -> pd.DataFrame:
    rows = []
    for s in students:
        ev = evals[s.code]
        for n, (a, b) in config.ANNEES.items():
            an = ev.annees[n]
            rows.append({"Code étudiant": s.code, "Nom et prénom": s.nom, "Filière": s.filiere,
                         "Année": n, "Moy. " + a: _f(an.s1.moyenne), "Moy. " + b: _f(an.s2.moyenne),
                         "Semestres": f"{a}: {an.s1.resultat} | {b}: {an.s2.resultat}",
                         "Moyenne annuelle": _f(an.moyenne), "Décision": an.statut,
                         "Motif": an.motif})
    df = pd.DataFrame(rows)
    # colonnes de moyennes communes aux 3 années
    df["Moy. semestre impair"] = [r.get("Moy. S1") or r.get("Moy. S3") or r.get("Moy. S5") or ""
                                  for r in rows]
    df["Moy. semestre pair"] = [r.get("Moy. S2") or r.get("Moy. S4") or r.get("Moy. S6") or ""
                                for r in rows]
    cols = ["Code étudiant", "Nom et prénom", "Filière", "Année", "Moy. semestre impair",
            "Moy. semestre pair", "Moyenne annuelle", "Décision", "Motif", "Semestres"]
    return df[cols]


def liste_mentions(students: List[Student], evals: Dict[str, EvalEtudiant], catalog,
                   mention: str) -> pd.DataFrame:
    rows = []
    for s in students:
        ev = evals[s.code]
        for sem in config.SEMESTRES:
            for m in ev.semestres[sem].modules:
                if s.grades.get(m.code) == mention:
                    rows.append({"Code étudiant": s.code, "Nom et prénom": s.nom,
                                 "Filière": s.filiere, "Année": annee_du_semestre(sem),
                                 "Semestre": sem, "Module": f"{m.code} - {m.nom}",
                                 "Mention": mention})
    return pd.DataFrame(rows, columns=["Code étudiant", "Nom et prénom", "Filière", "Année",
                                       "Semestre", "Module", "Mention"])


def fiche_etudiant(student: Student, ev: EvalEtudiant, catalog) -> pd.DataFrame:
    rows = []
    for sem in config.SEMESTRES:
        for m in ev.semestres[sem].modules:
            v = student.grades.get(m.code)
            rows.append({"Semestre": sem, "Module": m.code, "Intitulé": m.nom,
                         "Note": "" if v is None else v, "Statut": ev.statuts.get(m.code, "")})
    return pd.DataFrame(rows, columns=["Semestre", "Module", "Intitulé", "Note", "Statut"])
