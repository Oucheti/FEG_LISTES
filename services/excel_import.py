"""Importation du fichier Excel des étudiants (format large : une colonne par module)."""
import math
import re
from dataclasses import dataclass, field
from typing import Dict, List

import pandas as pd

from .models import ModuleInfo, Student
from .modules_service import identifier_filiere, parse_code

MODULE_RE = re.compile(r"^(S[1-6]) - (.*) \((EC\d{2}[EG](?:-[A-Z]+)?)\)\s*$")

ALIASES = {
    "code": ["CNE", "code_massar", "Code", "Code étudiant", "Code etudiant"],
    "nom": ["Nom et prénom", "Nom et prenom", "nom_prenom_etud_fr"],
    "nom_fr": ["Nom Fr", "Nom FR", "Nom", "NOM"],
    "prenom_fr": ["Prénom Fr", "Prenom Fr", "Prénom", "Prenom", "PRENOM"],
    "filiere": ["Filière", "Filiere", "Libelle Filiere"],
    "niveau": ["Niveau", "niveau"],
    "id_etudiant": ["Id_etudiant", "ID_Inscription"],
    "sexe": ["Sexe", "sexe_etudiant"],
    "email": ["Email", "email_etudiant"],
}


@dataclass
class ImportResult:
    students: List[Student]
    catalog: Dict[str, ModuleInfo]
    sheet: str
    warnings: List[str] = field(default_factory=list)


def parse_note(v):
    """float, 'ABS', 'CD' ou None (vide, '—', texte inconnu)."""
    if v is None:
        return None
    if isinstance(v, float) and math.isnan(v):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().upper().replace(",", ".")
    if s in ("ABS", "CD"):
        return s
    try:
        return float(s)
    except ValueError:
        return None


def _col(df, key):
    for name in ALIASES[key]:
        if name in df.columns:
            return name
    return None


def import_excel(path: str, sheet: str = None) -> ImportResult:
    xl = pd.ExcelFile(path)
    if sheet is None:
        sheet = "Etudiants + notes" if "Etudiants + notes" in xl.sheet_names else xl.sheet_names[0]
    df = xl.parse(sheet, dtype=object)
    warnings: List[str] = []

    c_code = _col(df, "code")
    if c_code is None:
        raise ValueError("Colonne CNE / code étudiant introuvable dans le fichier.")
    cols = {k: _col(df, k) for k in ALIASES}

    catalog: Dict[str, ModuleInfo] = {}
    mod_cols = []
    for c in df.columns:
        m = MODULE_RE.match(str(c))
        if not m:
            continue
        sem, nom, code = m.group(1), m.group(2).strip(), m.group(3)
        info = parse_code(code)
        if info is None or info[0] != sem:
            warnings.append(f"Colonne ignorée (code/semestre incohérent) : {c}")
            continue
        catalog.setdefault(code, ModuleInfo(code, sem, info[1], nom, info[2], info[3]))
        mod_cols.append((c, code))
    if cols["nom_fr"] is None:
        warnings.append("Colonnes « Nom » et « Prénom » séparées absentes : les listes nominatives "
                        "seront triées sur le nom complet.")
    if not catalog:
        raise ValueError("Aucune colonne de module (format « S1 - Nom (EC11E) ») trouvée.")

    def txt(row, key):
        c = cols[key]
        if c is None or pd.isna(row[c]):
            return ""
        v = row[c]
        return str(int(v)) if isinstance(v, float) and v.is_integer() else str(v).strip()

    students: List[Student] = []
    vus = set()
    for _, row in df.iterrows():
        code = txt(row, "code")
        if not code:
            continue                      # ligne vide / remarque
        code = code.upper()
        if code in vus:
            warnings.append(f"CNE en double ignoré : {code}")
            continue
        vus.add(code)
        filiere = txt(row, "filiere")
        tronc, suffixe = identifier_filiere(filiere)
        nom_fr, prenom_fr = txt(row, "nom_fr"), txt(row, "prenom_fr")
        nom_complet = txt(row, "nom") or f"{nom_fr} {prenom_fr}".strip()
        if not nom_fr:                     # pas de colonnes Nom / Prénom séparées
            nom_fr, prenom_fr = nom_complet, ""
        s = Student(code=code, nom=nom_complet, filiere=filiere, nom_fr=nom_fr, prenom_fr=prenom_fr,
                    niveau=txt(row, "niveau"), id_etudiant=txt(row, "id_etudiant"),
                    sexe=txt(row, "sexe"), suffixe=suffixe, tronc=tronc,
                    email=txt(row, "email"),
                    parcours_source="Inscription" if suffixe else "")
        for c, mcode in mod_cols:
            s.grades[mcode] = parse_note(row[c])
        students.append(s)
    return ImportResult(students, catalog, sheet, warnings)


def import_excels(paths: List[str]) -> ImportResult:
    """Importe plusieurs fichiers (ex. tronc commun Économie + Gestion + parcours) et les fusionne."""
    students: List[Student] = []
    catalog: Dict[str, ModuleInfo] = {}
    warnings: List[str] = []
    vus = set()
    for p in paths:
        r = import_excel(p)
        catalog.update({k: v for k, v in r.catalog.items() if k not in catalog})
        warnings += [f"{p.replace(chr(92), '/').split('/')[-1]} : {w}" for w in r.warnings]
        for s in r.students:
            if s.code in vus:
                warnings.append(f"CNE présent dans plusieurs fichiers, première occurrence gardée : {s.code}")
                continue
            vus.add(s.code)
            students.append(s)
    return ImportResult(students, catalog, f"{len(paths)} fichier(s)", warnings)
