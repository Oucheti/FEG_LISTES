"""Lecture des choix de spécialité reçus (Excel / CSV) et validation."""
import csv
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import pandas as pd

import config
from .models import Student
from .modules_service import nom_parcours, sans_accents

MOTS_PARCOURS = [("econometrie", "E"), ("politique", "P"), ("marketing", "CM"), ("commerce", "CM"),
                 ("comptabilite", "CFF"), ("finance", "CFF"), ("fiscalite", "CFF")]


@dataclass
class ChoixResult:
    valides: Dict[str, str] = field(default_factory=dict)      # CNE -> suffixe
    rejetes: List[str] = field(default_factory=list)


def suffixe_depuis_texte(texte) -> Optional[str]:
    t = sans_accents(texte)
    for mot, suf in MOTS_PARCOURS:
        if mot in t:
            return suf
    return None


def _lire_table(path: str) -> pd.DataFrame:
    if path.lower().endswith((".xlsx", ".xlsm", ".xls")):
        return pd.read_excel(path, dtype=str)
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        echantillon = f.read(4096)
    try:
        sep = csv.Sniffer().sniff(echantillon, delimiters=";,\t").delimiter
    except csv.Error:
        sep = ";"
    return pd.read_csv(path, sep=sep, dtype=str, encoding="utf-8-sig")


def lire_choix(path: str, students: List[Student]) -> ChoixResult:
    df = _lire_table(path)
    col_cne = next((c for c in df.columns if any(k in sans_accents(c) for k in ("cne", "massar", "code"))), None)
    col_par = next((c for c in df.columns if any(k in sans_accents(c)
                                                for k in ("parcours", "specialite", "choix", "filiere"))), None)
    if col_cne is None or col_par is None:
        raise ValueError("Colonnes introuvables : le fichier doit contenir une colonne CNE "
                         "et une colonne Parcours (ou Spécialité / Choix).")
    par_code = {s.code: s for s in students}
    res = ChoixResult()
    for i, row in df.iterrows():
        cne = str(row[col_cne]).strip().upper()
        if not cne or cne == "NAN":
            continue
        ligne = i + 2
        suf = suffixe_depuis_texte(row[col_par])
        s = par_code.get(cne)
        if s is None:
            res.rejetes.append(f"Ligne {ligne} : CNE {cne} introuvable parmi les étudiants importés.")
        elif suf is None:
            res.rejetes.append(f"Ligne {ligne} : parcours non reconnu pour {cne} ({row[col_par]}).")
        elif s.parcours_source == "Inscription":
            res.rejetes.append(f"Ligne {ligne} : {cne} est déjà inscrit en parcours "
                               f"({nom_parcours(s.tronc, s.suffixe)}), choix ignoré.")
        elif suf not in [x for x, _ in config.PARCOURS.get(s.tronc, [])]:
            res.rejetes.append(f"Ligne {ligne} : parcours « {row[col_par]} » impossible depuis le "
                               f"tronc commun {config.TRONCS.get(s.tronc, '?')} ({cne}).")
        else:
            res.valides[cne] = suf        # en cas de réponses multiples, la dernière l'emporte
    return res
