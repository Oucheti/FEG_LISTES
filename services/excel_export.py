"""Exportations Excel pour l'administration."""
import os
from typing import Dict, List

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


def ecrire_excel(path: str, feuilles: Dict[str, pd.DataFrame]) -> str:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with pd.ExcelWriter(path, engine="openpyxl") as w:
        for nom, df in feuilles.items():
            df.to_excel(w, sheet_name=nom[:31], index=False)
            ws = w.sheets[nom[:31]]
            ws.freeze_panes = "A2"
            for c in ws[1]:
                c.font = Font(name="Arial", bold=True, color="FFFFFF")
                c.fill = PatternFill("solid", fgColor="1F4E78")
                c.alignment = Alignment(wrap_text=True, vertical="center")
            for i, col in enumerate(df.columns, 1):
                longueur = max([len(str(col))] + [len(str(v)) for v in df[col].head(300)])
                ws.column_dimensions[get_column_letter(i)].width = min(max(longueur + 2, 10), 45)
            if len(df.columns):
                ws.auto_filter.ref = ws.dimensions
    return path


def exporter_planning(session, periode: str, path: str) -> str:
    p = session.planning(periode)
    return ecrire_excel(path, {"Par étudiant": p.par_etudiant, "Détail": p.detail,
                               "Par module": p.par_module})


def exporter_resultats(session, path: str) -> str:
    return ecrire_excel(path, {"Résultats": session.resultats()})


def exporter_validation(session, path: str) -> str:
    return ecrire_excel(path, {"Validation années": session.validation_annees()})


def exporter_liste(session, mention: str, path: str) -> str:
    return ecrire_excel(path, {mention: session.liste(mention)})


def exporter_ajout_unite(session, path: str) -> str:
    frames = [session.planning(p).ajout_unite for p in ("Automne", "Printemps")]
    return ecrire_excel(path, {"Ajout de l'unité": pd.concat(frames, ignore_index=True)})


def exporter_fiche(session, code: str, path: str) -> str:
    s = session.etudiant(code)
    info = pd.DataFrame({"Champ": ["Code (CNE)", "Nom et prénom", "Filière", "Niveau"],
                         "Valeur": [s.code, s.nom, s.filiere, s.niveau]})
    feuilles = {"Fiche": info, "Notes et statuts": session.fiche(code)}
    for p in ("Automne", "Printemps"):
        d = session.planning(p).detail
        feuilles[f"Examens {p}"] = d[d["Code étudiant"] == code]
    return ecrire_excel(path, feuilles)


def exporter_specialite(session, path: str) -> str:
    return ecrire_excel(path, {"Résumé": session.resume_parcours(),
                               "Concernés S5": session.concernes("S5"),
                               "Concernés S6": session.concernes("S6"),
                               "Par parcours": session.par_parcours(),
                               "À informer": session.a_informer()})


def exporter_a_informer(session, path: str, lien: str = "", date_limite: str = "") -> str:
    """Liste des étudiants à informer + texte du message + modèle de saisie des réponses."""
    from .formulaire import message_information
    liste = session.a_informer()
    msg = pd.DataFrame({"Message à envoyer": message_information(lien, date_limite).split("\n")})
    modele = pd.DataFrame({"CNE": [], "Parcours": []})
    return ecrire_excel(path, {"À informer": liste, "Message": msg, "Modèle réponses": modele})


def exporter_tout(session, dossier: str) -> List[str]:
    j = lambda n: os.path.join(dossier, n)
    return [
        exporter_planning(session, "Automne", j("Planning_Automne.xlsx")),
        exporter_planning(session, "Printemps", j("Planning_Printemps.xlsx")),
        exporter_resultats(session, j("Resultats.xlsx")),
        exporter_liste(session, "CD", j("Etudiants_CD.xlsx")),
        exporter_liste(session, "ABS", j("Etudiants_ABS.xlsx")),
        exporter_validation(session, j("Validation_Annees.xlsx")),
        exporter_ajout_unite(session, j("Ajout_Unite.xlsx")),
        exporter_specialite(session, j("Etudiants_Specialite.xlsx")),
    ]
