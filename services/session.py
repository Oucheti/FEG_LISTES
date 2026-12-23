"""Session de travail : données importées + tous les calculs (partagée GUI / CLI)."""
from typing import Dict, List, Optional

import pandas as pd

from . import compensation_service as comp
from . import planning_service as plan
from . import resultats_service as res
from . import specialite_service as spe
from .choix_service import ChoixResult, lire_choix
from .excel_import import ImportResult, import_excels
from .models import ModuleInfo, Student


class Session:
    def __init__(self):
        self.students: List[Student] = []
        self.catalog: Dict[str, ModuleInfo] = {}
        self.evals: Dict[str, comp.EvalEtudiant] = {}
        self.source: str = ""
        self.warnings: List[str] = []
        self.choix: Dict[str, str] = {}      # CNE -> parcours choisi (suffixe)
        self._plannings: Dict[str, plan.PlanningResult] = {}

    @property
    def charge(self) -> bool:
        return bool(self.students)

    def charger_fichier(self, path: str) -> ImportResult:
        return self.charger_fichiers([path])

    def charger_fichiers(self, paths: List[str]) -> ImportResult:
        r = import_excels(list(paths))
        self.definir_donnees(r.students, r.catalog,
                             paths[0] if len(paths) == 1 else r.sheet)
        self.warnings = r.warnings
        return r

    def definir_donnees(self, students, catalog, source="", choix=None):
        self.students, self.catalog, self.source = students, catalog, source
        if choix is not None:
            self.choix = dict(choix)
        self.recalculer()

    def importer_choix(self, path: str) -> ChoixResult:
        r = lire_choix(path, self.students)
        self.choix.update(r.valides)
        self.recalculer()
        return r

    def appliquer_choix(self):
        """Affecte le parcours choisi aux étudiants encore en tronc commun."""
        for s in self.students:
            if s.parcours_source == "Inscription":
                continue
            suf = self.choix.get(s.code)
            s.suffixe, s.parcours_source = (suf, "Choix") if suf else (None, "")

    def recalculer(self):
        self.appliquer_choix()
        self.evals = {s.code: comp.evaluer_etudiant(s, self.catalog) for s in self.students}
        self._plannings = {}

    def planning(self, periode: str) -> plan.PlanningResult:
        if periode not in self._plannings:
            self._plannings[periode] = plan.calculer_planning(
                self.students, self.evals, self.catalog, periode)
        return self._plannings[periode]

    def etudiant(self, code: str) -> Optional[Student]:
        return next((s for s in self.students if s.code == code), None)

    # spécialité
    def concernes(self, semestre: str):
        return spe.concernes(self.students, self.evals, self.catalog, semestre)

    def par_parcours(self):
        return spe.par_parcours(self.concernes("S5"), self.concernes("S6"))

    def resume_parcours(self):
        return spe.resume_parcours(self.concernes("S5"), self.concernes("S6"))

    def a_informer(self):
        return spe.a_informer(self.concernes("S5"), self.concernes("S6"))

    # tableaux
    def resultats(self) -> pd.DataFrame:
        return res.tableau_resultats(self.students, self.evals)

    def validation_annees(self) -> pd.DataFrame:
        return res.validation_annees(self.students, self.evals)

    def liste(self, mention: str) -> pd.DataFrame:
        return res.liste_mentions(self.students, self.evals, self.catalog, mention)

    def fiche(self, code: str) -> pd.DataFrame:
        s = self.etudiant(code)
        return res.fiche_etudiant(s, self.evals[code], self.catalog)

    def statistiques(self) -> dict:
        n = len(self.students)
        st = {"Étudiants": n}
        for f in sorted({s.filiere for s in self.students}):
            st[f"  {f or '(filière vide)'}"] = sum(1 for s in self.students if s.filiere == f)
        for a in (1, 2, 3):
            st[f"Année {a} validée"] = sum(1 for s in self.students
                                           if self.evals[s.code].annees[a].valide)
        st["Licence complète"] = sum(1 for s in self.students if self.evals[s.code].diplome)
        st["Mentions CD"] = len(self.liste("CD"))
        st["Mentions ABS"] = len(self.liste("ABS"))
        d5, d6 = self.concernes("S5"), self.concernes("S6")
        st["Concernés par S5"] = len(d5)
        st["Concernés par S6"] = len(d6)
        st["Parcours à choisir (S5/S6)"] = len(spe.a_informer(d5, d6))
        st["Choix de parcours reçus"] = len(self.choix)
        for p in ("Automne", "Printemps"):
            pr = self.planning(p)
            st[f"{p} : lignes d'examen"] = len(pr.detail)
            st[f"{p} : ajouts de l'unité"] = len(pr.ajout_unite)
        return st
