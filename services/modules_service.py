"""Catalogue des modules et règles d'accès aux modules d'un étudiant."""
import re
import unicodedata
from typing import Dict, List, Optional, Tuple

import config
from .models import ModuleInfo, Student

CODE_RE = re.compile(r"^EC(\d)(\d)([EG])(?:-([A-Z]+))?$")


def sans_accents(texte: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(texte))
                   if unicodedata.category(c) != "Mn").lower()


def parse_code(code: str):
    """Retourne (semestre, ordre, suffixe, tronc) ou None."""
    m = CODE_RE.match(str(code).strip())
    if not m:
        return None
    return f"S{m.group(1)}", int(m.group(2)), m.group(4), m.group(3)


def identifier_filiere(filiere: str) -> Tuple[Optional[str], Optional[str]]:
    """(tronc, suffixe du parcours) d'après l'intitulé de filière ; (None, None) si inconnue."""
    norm = sans_accents(filiere)
    for mot, tronc, suffixe in config.FILIERES:
        if mot in norm:
            return tronc, suffixe
    return None, None


def nom_parcours(tronc: Optional[str], suffixe: Optional[str]) -> str:
    for suf, nom in config.PARCOURS.get(tronc, []):
        if suf == suffixe:
            return nom
    return ""


def parcours_possibles(tronc: Optional[str]) -> List[str]:
    return [nom for _, nom in config.PARCOURS.get(tronc, [])]


def annee_du_semestre(semestre: str) -> int:
    return (int(semestre[1]) + 1) // 2


def modules_du_semestre(student: Student, catalog: Dict[str, ModuleInfo],
                        semestre: str) -> List[ModuleInfo]:
    """Modules du semestre pour le tronc et le parcours de l'étudiant, dans l'ordre.
    Les modules de spécialité (S5/S6) ne concernent que les étudiants du parcours."""
    mods = [m for m in catalog.values()
            if m.semestre == semestre
            and (m.tronc is None or m.tronc == student.tronc)
            and (m.suffixe is None or m.suffixe == student.suffixe)]
    return sorted(mods, key=lambda m: m.ordre)


def modules_de_la_periode(student: Student, catalog: Dict[str, ModuleInfo],
                          periode: str) -> List[ModuleInfo]:
    """Tous les modules de la période, ordre de progression : S1, S3, S5 (ou S2, S4, S6)."""
    out: List[ModuleInfo] = []
    for sem in config.PERIODES[periode]:
        out.extend(modules_du_semestre(student, catalog, sem))
    return out
