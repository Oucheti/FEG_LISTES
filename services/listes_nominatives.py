"""Listes nominatives provisoires : étudiants inscrits par module, avec numéro de groupe.

Une liste = un tronc commun (semestres S1 à S4) ou un parcours (S5 / S6) pour un semestre.
Un étudiant figure dans la liste s'il a au moins un module de ce semestre dans son planning
d'examens ; une case est remplie (« Groupe n ») pour chaque module où il est inscrit, vide sinon.
Pour chaque module, les inscrits sont triés par ordre alphabétique (nom, prénom) puis répartis
en groupes consécutifs de même effectif.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

import config
from .models import ModuleInfo

SEMESTRES_PARCOURS = ("S5", "S6")
CROIX = "X"          # 0 groupe : une croix marque l'inscription au module


@dataclass
class Categorie:
    cle: str                 # ex. TC-E, P-E-P
    titre: str               # ex. « Tronc commun Économie »
    tronc: str               # E ou G
    suffixe: str = None      # None = tronc commun ; sinon suffixe du parcours


def categories() -> List[Categorie]:
    out = []
    for t, nom in config.TRONCS.items():
        out.append(Categorie(f"TC-{t}", f"Tronc commun {nom}", t))
    for t, lst in config.PARCOURS.items():
        for suf, nom in lst:
            out.append(Categorie(f"P-{t}-{suf}", nom, t, suf))
    return out


@dataclass
class ListeNominative:
    categorie: Categorie
    semestre: str
    periode: str
    modules: List[ModuleInfo]
    lignes: List[dict] = field(default_factory=list)   # cne, nom, prenom, groupes{code: n}
    n_groupes: int = 3

    @property
    def titre(self) -> str:
        return self.categorie.titre

    @property
    def nom_fichier(self) -> str:
        return f"Liste_{self.categorie.cle}_{self.semestre}"

    def repere(self, g) -> str:
        """Texte de la case : « Groupe n », ou une croix si le nombre de groupes est 0."""
        if not g:
            return ""
        return CROIX if self.n_groupes == 0 else f"Groupe {g}"

    def effectifs(self) -> Dict[str, List[int]]:
        res = {}
        for m in self.modules:
            c = [0] * max(1, self.n_groupes)
            for l in self.lignes:
                g = l["groupes"].get(m.code)
                if g:
                    c[g - 1] += 1
            res[m.code] = c
        return res


def masquer_cne(cne: str) -> str:
    """M149064502 -> M14****502"""
    return f"{cne[:3]}****{cne[-3:]}" if len(cne) >= 7 else cne


def cle_tri(s):
    return (s.nom_fr.casefold(), s.prenom_fr.casefold(), s.code)


def tailles_groupes(total: int, n: int) -> List[int]:
    base, reste = divmod(total, n)
    return [base + (1 if i < reste else 0) for i in range(n)]


def affecter_groupes(students_tries, n: int) -> Dict[str, int]:
    """students_tries : liste d'étudiants déjà triée ; retourne {code: n° de groupe}."""
    res, i = {}, 0
    for g, taille in enumerate(tailles_groupes(len(students_tries), n), 1):
        for s in students_tries[i:i + taille]:
            res[s.code] = g
        i += taille
    return res


def modules_de_la_liste(catalog, cat: Categorie, semestre: str) -> List[ModuleInfo]:
    mods = [m for m in catalog.values()
            if m.semestre == semestre and m.tronc in (None, cat.tronc)
            and (m.suffixe == cat.suffixe)]
    return sorted(mods, key=lambda m: m.ordre)


def construire_listes(session, periode: str, semestres=None, cles=None,
                      n_groupes: int = 3) -> List[ListeNominative]:
    n_groupes = max(0, int(n_groupes))      # 0 = pas de groupes : une croix par module
    n_eff = max(1, n_groupes)
    semestres = list(semestres or config.PERIODES[periode])
    detail = session.planning(periode).detail
    inscrits: Dict[Tuple[str, str], set] = {}
    for (sem, mod), g in detail.groupby(["Semestre", "Code module"]):
        inscrits[(sem, mod)] = set(g["Code étudiant"])
    par_code = {s.code: s for s in session.students}
    listes = []
    for sem in semestres:
        for cat in categories():
            if cles is not None and cat.cle not in cles:
                continue
            if (sem in SEMESTRES_PARCOURS) != (cat.suffixe is not None):
                continue                     # tronc commun : S1-S4 ; parcours : S5-S6
            mods = modules_de_la_liste(session.catalog, cat, sem)
            if not mods:
                continue
            par_module = {m.code: sorted([par_code[c] for c in inscrits.get((sem, m.code), ())
                                          if c in par_code and par_code[c].tronc == cat.tronc],
                                         key=cle_tri) for m in mods}
            groupes = {code: affecter_groupes(lst, n_eff) for code, lst in par_module.items()}
            tous = {s.code: s for lst in par_module.values() for s in lst}
            if not tous:
                continue
            lignes = [{"cne": s.code, "nom": s.nom_fr, "prenom": s.prenom_fr,
                       "groupes": {code: groupes[code][s.code] for code in groupes
                                   if s.code in groupes[code]}}
                      for s in sorted(tous.values(), key=cle_tri)]
            listes.append(ListeNominative(cat, sem, periode, mods, lignes, n_groupes))
    return listes


def exporter_listes_excel(listes: List[ListeNominative], path: str, masquer: bool = True,
                          fusionner: bool = False) -> str:
    import pandas as pd
    from .excel_export import ecrire_excel
    feuilles, resume = {}, []
    for l in listes:
        rows = []
        for x in l.lignes:
            r = {"CNE": masquer_cne(x["cne"]) if masquer else x["cne"]}
            if fusionner:
                r["Nom et prénom"] = f"{x['nom']} {x['prenom']}".strip()
            else:
                r["Nom"], r["Prénom"] = x["nom"], x["prenom"]
            for m in l.modules:
                r[m.code] = l.repere(x["groupes"].get(m.code))
            rows.append(r)
        nom = f"{l.categorie.cle} {l.semestre}"[:31]
        feuilles[nom] = pd.DataFrame(rows)
        for m in l.modules:
            eff = l.effectifs()[m.code]
            r = {"Liste": l.titre, "Semestre": l.semestre, "Module": m.code, "Intitulé": m.nom,
                 "Inscrits": sum(eff)}
            if l.n_groupes:
                r.update({f"Groupe {i}": n for i, n in enumerate(eff, 1)})
            resume.append(r)
    feuilles = {"Effectifs": pd.DataFrame(resume), **feuilles}
    return ecrire_excel(path, feuilles)
