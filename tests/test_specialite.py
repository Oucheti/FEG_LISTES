"""Tests de la gestion des deux troncs communs et des parcours de spécialité."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.models import ModuleInfo, Student
from services.session import Session


def catalogue():
    cat = {}
    for tr in "EG":
        for sem in ("S1", "S2", "S3", "S4"):
            for i in range(1, 8):
                c = f"EC{sem[1]}{i}{tr}"
                cat[c] = ModuleInfo(c, sem, i, c, None, tr)
    for tr, sufs in (("E", ("E", "P")), ("G", ("CM", "CFF"))):
        for suf in sufs:
            for sem in ("S5", "S6"):
                for i in range(1, 8):
                    c = f"EC{sem[1]}{i}{tr}-{suf}"
                    cat[c] = ModuleInfo(c, sem, i, c, suf, tr)
    return cat


CAT = catalogue()


def etu(code, tronc, valides_sem=(), suffixe=None, extra_valides=(), inscrit=False):
    g = {c: None for c in CAT}
    for c in CAT:
        m = CAT[c]
        if m.tronc == tronc and m.suffixe is None and m.semestre in valides_sem:
            g[c] = 15.0
    for c in extra_valides:
        g[c] = 15.0
    return Student(code=code, nom=code, filiere="", suffixe=suffixe, tronc=tronc, grades=g,
                   parcours_source="Inscription" if inscrit else "")


def session(*students):
    s = Session()
    s.definir_donnees(list(students), CAT)
    return s


class Specialite(unittest.TestCase):
    def test_premiere_annee_non_concerne(self):
        s = session(etu("A1", "E"))
        self.assertTrue(s.concernes("S5").empty)

    def test_tronc_termine_parcours_a_choisir(self):
        s = session(etu("A1", "E", ("S1", "S2", "S3", "S4")))
        d = s.concernes("S5")
        self.assertEqual(len(d), 1)
        r = d.iloc[0]
        self.assertEqual(r["Statut parcours"], "À choisir")
        self.assertEqual(r["Nb modules de spécialité"], 7)
        self.assertIn("Econométrie", r["Parcours possibles"])
        self.assertIn("Politiques économiques", r["Parcours possibles"])
        self.assertNotIn("Commerce", r["Parcours possibles"])
        self.assertEqual(len(s.concernes("S6")), 1)

    def test_modules_restants_comptent(self):
        # 2 modules S3 non validés -> 5 modules de spécialité + 2 en ajout de l'unité (reste <= 2) = 7
        valides = [f"EC{i}{n}E" for i in (1, 2, 4) for n in range(1, 8)] + \
                  [f"EC3{n}E" for n in range(1, 6)]
        s = session(etu("A1", "E", extra_valides=valides))
        r = s.concernes("S5").iloc[0]
        self.assertEqual(r["Nb modules de spécialité"], 7)
        self.assertIn("EC36E, EC37E", r["Modules à passer"])

    def test_modules_restants_sans_ajout(self):
        # 3 modules S3 non validés -> 4 modules de spécialité (il en reste 3 > 2 : pas d'ajout)
        valides = [f"EC{i}{n}E" for i in (1, 2, 4) for n in range(1, 8)] + \
                  [f"EC3{n}E" for n in range(1, 5)]
        r = session(etu("A1", "E", extra_valides=valides)).concernes("S5").iloc[0]
        self.assertEqual(r["Nb modules de spécialité"], 4)

    def test_concerne_des_un_module_meme_avec_modules_restants(self):
        # parcours choisi, 3 modules S3 restants -> 4 modules S5
        valides = [f"EC{i}{n}G" for i in (1, 2, 4) for n in range(1, 8)] + \
                  [f"EC3{n}G" for n in range(1, 5)]
        s = session(etu("B1", "G", suffixe="CM", extra_valides=valides, inscrit=True))
        d = s.concernes("S5")
        self.assertEqual(len(d), 1)
        self.assertEqual(d.iloc[0]["Nb modules de spécialité"], 4)
        self.assertTrue(all(c.endswith("-CM") for c in d.iloc[0]["Modules de spécialité"].split(", ")))

    def test_pas_de_modules_des_autres_parcours(self):
        full = ("S1", "S2", "S3", "S4")
        s = session(etu("A1", "E", full, suffixe="P", inscrit=True),
                    etu("B1", "G", full, suffixe="CFF", inscrit=True))
        d = s.concernes("S5").set_index("Code étudiant")
        self.assertTrue(all(c.endswith("E-P") for c in d.loc["A1", "Modules de spécialité"].split(", ")))
        self.assertTrue(all(c.endswith("G-CFF") for c in d.loc["B1", "Modules de spécialité"].split(", ")))

    def test_choix_applique_et_valide(self):
        full = ("S1", "S2", "S3", "S4")
        s = session(etu("A1", "E", full), etu("B1", "G", full))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "choix.csv")
            with open(p, "w", encoding="utf-8") as f:
                f.write("CNE;Parcours\nA1;Politique économique\nB1;Econométrie\nZ9;Commerce et Marketing\n")
            r = s.importer_choix(p)
        self.assertEqual(r.valides, {"A1": "P"})
        self.assertEqual(len(r.rejetes), 2)                 # B1 (tronc incompatible) et Z9 (inconnu)
        d5 = s.concernes("S5").set_index("Code étudiant")
        self.assertEqual(d5.loc["A1", "Statut parcours"], "Choix reçu")
        self.assertEqual(d5.loc["A1", "Parcours"], "Politiques économiques")
        self.assertEqual(d5.loc["B1", "Statut parcours"], "À choisir")
        self.assertEqual(list(s.a_informer()["Code étudiant"]), ["B1"])

    def test_choix_ne_remplace_pas_inscription(self):
        full = ("S1", "S2", "S3", "S4")
        s = session(etu("A1", "E", full, suffixe="E", inscrit=True))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "c.csv")
            with open(p, "w", encoding="utf-8") as f:
                f.write("CNE;Parcours\nA1;Politiques économiques\n")
            r = s.importer_choix(p)
        self.assertEqual(r.valides, {})
        self.assertEqual(s.etudiant("A1").suffixe, "E")

    def test_resume_et_export(self):
        from services import excel_export
        full = ("S1", "S2", "S3", "S4")
        s = session(etu("A1", "E", full), etu("B1", "G", full, suffixe="CM", inscrit=True))
        resume = s.resume_parcours()
        self.assertEqual(set(resume["Parcours"]), {"À choisir", "Commerce et Marketing"})
        with tempfile.TemporaryDirectory() as d:
            excel_export.exporter_specialite(s, os.path.join(d, "x.xlsx"))
            excel_export.exporter_a_informer(s, os.path.join(d, "y.xlsx"), "https://exemple.ma/choix", "30/06")
            self.assertTrue(os.path.exists(os.path.join(d, "y.xlsx")))


if __name__ == "__main__":
    unittest.main()
