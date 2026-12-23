"""Sauvegarde locale SQLite de la dernière session importée (+ choix de spécialité)."""
import json
import sqlite3
from typing import Dict, List, Optional, Tuple

import config
from services.models import ModuleInfo, Student


def _connect(path=None):
    con = sqlite3.connect(path or config.DB_PATH)
    cols = [r[1] for r in con.execute("PRAGMA table_info(etudiants)")]
    if cols and ("tronc" not in cols or "nom_fr" not in cols):             # ancienne version du schéma
        con.executescript("DROP TABLE etudiants; DROP TABLE notes; DROP TABLE meta;")
    con.executescript("""
        CREATE TABLE IF NOT EXISTS meta(cle TEXT PRIMARY KEY, valeur TEXT);
        CREATE TABLE IF NOT EXISTS etudiants(code TEXT PRIMARY KEY, nom TEXT, filiere TEXT,
            niveau TEXT, id_etudiant TEXT, sexe TEXT, suffixe TEXT, tronc TEXT, email TEXT,
            parcours_source TEXT, nom_fr TEXT, prenom_fr TEXT);
        CREATE TABLE IF NOT EXISTS notes(code TEXT, module TEXT, valeur TEXT,
            PRIMARY KEY(code, module));
        CREATE TABLE IF NOT EXISTS choix(code TEXT PRIMARY KEY, parcours TEXT);
    """)
    return con


def sauvegarder(students: List[Student], catalog: Dict[str, ModuleInfo], source: str,
                choix: Dict[str, str] = None, path=None):
    con = _connect(path)
    with con:
        for t in ("etudiants", "notes", "meta"):
            con.execute(f"DELETE FROM {t}")
        con.execute("INSERT INTO meta VALUES('source', ?)", (source,))
        con.execute("INSERT INTO meta VALUES('catalogue', ?)", (json.dumps(
            [[m.code, m.semestre, m.ordre, m.nom, m.suffixe, m.tronc] for m in catalog.values()]),))
        # le parcours « Choix » n'est pas stocké dans l'étudiant : il vient de la table choix
        con.executemany("INSERT INTO etudiants VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                        [(s.code, s.nom, s.filiere, s.niveau, s.id_etudiant, s.sexe,
                          s.suffixe if s.parcours_source == "Inscription" else None,
                          s.tronc, s.email,
                          "Inscription" if s.parcours_source == "Inscription" else "",
                          s.nom_fr, s.prenom_fr)
                         for s in students])
        con.executemany("INSERT INTO notes VALUES(?,?,?)",
                        [(s.code, m, None if v is None else str(v))
                         for s in students for m, v in s.grades.items()])
        if choix is not None:
            con.execute("DELETE FROM choix")
            con.executemany("INSERT INTO choix VALUES(?,?)", list(choix.items()))
    con.close()


def sauvegarder_choix(choix: Dict[str, str], path=None):
    con = _connect(path)
    with con:
        con.execute("DELETE FROM choix")
        con.executemany("INSERT INTO choix VALUES(?,?)", list(choix.items()))
    con.close()


def charger(path=None) -> Optional[Tuple[List[Student], Dict[str, ModuleInfo], str, Dict[str, str]]]:
    con = _connect(path)
    meta = dict(con.execute("SELECT cle, valeur FROM meta").fetchall())
    if "catalogue" not in meta:
        con.close()
        return None
    catalog = {c: ModuleInfo(c, sem, int(o), nom, suf, tronc)
               for c, sem, o, nom, suf, tronc in json.loads(meta["catalogue"])}
    students = {r[0]: Student(code=r[0], nom=r[1], filiere=r[2], niveau=r[3], id_etudiant=r[4],
                              sexe=r[5], suffixe=r[6], tronc=r[7], email=r[8], parcours_source=r[9],
                              nom_fr=r[10], prenom_fr=r[11])
                for r in con.execute("SELECT code, nom, filiere, niveau, id_etudiant, sexe, suffixe, "
                                     "tronc, email, parcours_source, nom_fr, prenom_fr FROM etudiants")}
    for code, mod, val in con.execute("SELECT code, module, valeur FROM notes"):
        if val is None:
            v = None
        elif val in ("ABS", "CD"):
            v = val
        else:
            v = float(val)
        students[code].grades[mod] = v
    choix = dict(con.execute("SELECT code, parcours FROM choix").fetchall())
    con.close()
    return list(students.values()), catalog, meta.get("source", ""), choix
