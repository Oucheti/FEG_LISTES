"""Notes éliminatoires, moyennes de semestre, compensations et statuts des modules.

Les notes individuelles ne sont JAMAIS modifiées : les statuts (validé par note,
par compensation de semestre, par compensation annuelle...) sont calculés à part.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import config
from .models import ModuleInfo, Student
from .modules_service import modules_du_semestre

# Statuts de module
V_NOTE = "Validé"
V_SEM = "Validé (compensation semestre)"
V_ANNEE = "Validé (compensation annuelle)"
NON_VALIDE = "Non validé"
ELIMINATOIRE = "Éliminatoire"
SANS_NOTE = "Sans note"


def arrondi(x: float) -> float:
    return round(x, config.ARRONDI_DECISIONS)


def est_mention(v) -> bool:
    return isinstance(v, str) and v in config.MENTIONS_ELIMINATOIRES


def est_eliminatoire(v) -> bool:
    """0-4, ABS et CD sont éliminatoires (aucune compensation possible)."""
    if est_mention(v):
        return True
    return isinstance(v, float) and v < config.SEUIL_ELIMINATOIRE


def valeur_calcul(v) -> Optional[float]:
    if est_mention(v):
        return 0.0 if config.MENTION_COMPTE_ZERO else None
    return v if isinstance(v, float) else None


@dataclass
class SemestreEval:
    semestre: str
    modules: List[ModuleInfo]
    notes: Dict[str, object]
    complet: bool = False
    moyenne: Optional[float] = None
    eliminatoires: List[str] = field(default_factory=list)
    cd: List[str] = field(default_factory=list)
    abs: List[str] = field(default_factory=list)
    manquants: List[str] = field(default_factory=list)
    valide: bool = False
    resultat: str = "Sans module"

    @property
    def a_modules(self) -> bool:
        return bool(self.modules)


@dataclass
class AnneeEval:
    annee: int
    s1: SemestreEval
    s2: SemestreEval
    moyenne: Optional[float] = None
    valide: bool = False
    statut: str = "Non applicable"
    motif: str = ""


@dataclass
class EvalEtudiant:
    semestres: Dict[str, SemestreEval]
    annees: Dict[int, AnneeEval]
    statuts: Dict[str, str]          # code module -> statut

    def valide(self, code: str) -> bool:
        return self.statuts.get(code, NON_VALIDE).startswith("Validé")

    @property
    def diplome(self) -> bool:
        return bool(self.statuts) and all(s.startswith("Validé") for s in self.statuts.values()) \
            and all(a.valide for a in self.annees.values() if a.s1.a_modules and a.s2.a_modules)


def evaluer_semestre(student: Student, catalog, semestre: str) -> SemestreEval:
    mods = modules_du_semestre(student, catalog, semestre)
    notes = {m.code: student.grades.get(m.code) for m in mods}
    ev = SemestreEval(semestre, mods, notes)
    if not mods:
        return ev
    vals = []
    for m in mods:
        v = notes[m.code]
        if v is None:
            ev.manquants.append(m.code)
            continue
        if est_eliminatoire(v):
            ev.eliminatoires.append(m.code)
        if v == "CD":
            ev.cd.append(m.code)
        if v == "ABS":
            ev.abs.append(m.code)
        vals.append(valeur_calcul(v))
    ev.complet = not ev.manquants and all(x is not None for x in vals)
    if ev.complet:
        ev.moyenne = arrondi(sum(vals) / len(mods))
    # même vocabulaire que les relevés d'origine
    if ev.manquants:
        ev.resultat = "Module sans note"
    elif ev.eliminatoires:
        ev.resultat = "Note < 5"
    elif ev.moyenne is not None and ev.moyenne < config.SEUIL_VALIDATION:
        ev.resultat = "Moyenne < 10"
    else:
        ev.resultat = "Validé"
    ev.valide = ev.resultat == "Validé"
    return ev


def evaluer_annee(annee: int, s1: SemestreEval, s2: SemestreEval) -> AnneeEval:
    a = AnneeEval(annee, s1, s2)
    if not (s1.a_modules and s2.a_modules):
        a.statut, a.motif = "Non applicable", "Semestre sans modules (filière non définie)"
        return a
    if not (s1.complet and s2.complet):
        a.statut, a.motif = "Non validée", "Notes manquantes"
        return a
    a.moyenne = arrondi((s1.moyenne + s2.moyenne) / 2)
    if s1.valide and s2.valide:
        a.valide, a.statut = True, "Validée"
    elif s1.eliminatoires or s2.eliminatoires:
        a.statut, a.motif = "Non validée", "Note éliminatoire (0-4, ABS ou CD)"
    elif s1.moyenne < config.SEUIL_ELIMINATOIRE or s2.moyenne < config.SEUIL_ELIMINATOIRE:
        a.statut, a.motif = "Non validée", "Moyenne d'un semestre < 5"
    elif a.moyenne >= config.SEUIL_VALIDATION:
        a.valide, a.statut = True, "Validée par compensation"
    else:
        a.statut, a.motif = "Non validée", "Moyenne annuelle < 10"
    return a


def evaluer_etudiant(student: Student, catalog) -> EvalEtudiant:
    sems = {s: evaluer_semestre(student, catalog, s) for s in config.SEMESTRES}
    annees = {n: evaluer_annee(n, sems[a], sems[b]) for n, (a, b) in config.ANNEES.items()}
    statuts: Dict[str, str] = {}
    for n, (a, b) in config.ANNEES.items():
        for sem in (sems[a], sems[b]):
            for m in sem.modules:
                v = student.grades.get(m.code)
                if isinstance(v, float) and v >= config.SEUIL_VALIDATION:
                    st = V_NOTE
                elif annees[n].valide:
                    st = V_ANNEE
                elif isinstance(v, float) and sem.valide:
                    # compensation entre modules : seulement si le semestre est validé
                    # (moyenne >= 10 ET aucune note éliminatoire dans le semestre)
                    st = V_SEM
                elif v is None:
                    st = SANS_NOTE
                elif est_eliminatoire(v):
                    st = ELIMINATOIRE
                else:
                    st = NON_VALIDE
                statuts[m.code] = st
    return EvalEtudiant(sems, annees, statuts)
