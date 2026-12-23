"""Tests des listes nominatives provisoires (groupes, tri, filières, PDF, Excel)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services import listes_nominatives as ln
from services.models import Student
from services.pdf_listes import OptionsPDF, generer_pdf, reportlab_disponible
from services.session import Session
from tests.test_specialite import CAT, etu


def etudiant(code, nom, prenom, tronc="E", **kw):
    s = etu(code, tronc, **kw)
    s.nom_fr, s.prenom_fr, s.nom = nom, prenom, f"{nom} {prenom}"
    return s


class Groupes(unittest.TestCase):
    def test_masque(self):
        self.assertEqual(ln.masquer_cne("M149064502"), "M14****502")

    def test_tailles_equilibrees(self):
        for total, n in ((800, 3), (10, 3), (2, 3), (0, 3), (7, 1)):
            t = ln.tailles_groupes(total, n)
            self.assertEqual(sum(t), total)
            self.assertLessEqual(max(t) - min(t), 1)

    def test_groupes_consecutifs_alphabetiques(self):
        etus = [etudiant(f"C{i}", nom, "X") for i, nom in enumerate(["abad", "ABBA", "Zahra", "ZED", "mourad", "Nadi"])]
        tries = sorted(etus, key=ln.cle_tri)
        self.assertEqual([e.nom_fr for e in tries], ["abad", "ABBA", "mourad", "Nadi", "Zahra", "ZED"])
        g = ln.affecter_groupes(tries, 3)
        self.assertEqual([g[e.code] for e in tries], [1, 1, 2, 2, 3, 3])


class Listes(unittest.TestCase):
    def setUp(self):
        self.s = Session()
        premiere = etudiant("A1", "Zniber", "Sara")                                  # S1 complet
        autre = etudiant("A2", "alaoui", "Omar")
        gestion = etudiant("G1", "Bennis", "Lina", "G")
        parcours = etudiant("P1", "Chraibi", "Yassine", valides_sem=("S1", "S2", "S3", "S4"),
                            suffixe="E", inscrit=True)
        self.s.definir_donnees([premiere, autre, gestion, parcours], CAT)

    def test_filieres_separees(self):
        listes = {(l.categorie.cle, l.semestre): l for l in ln.construire_listes(self.s, "Automne")}
        eco = listes[("TC-E", "S1")]
        self.assertEqual([x["cne"] for x in eco.lignes], ["A2", "A1"])               # tri alphabétique
        self.assertEqual([x["cne"] for x in listes[("TC-G", "S1")].lignes], ["G1"])
        self.assertEqual([x["cne"] for x in listes[("P-E-E", "S5")].lignes], ["P1"])
        self.assertNotIn(("P-G-CM", "S5"), listes)                                    # aucun inscrit
        self.assertTrue(all(m.suffixe == "E" for m in listes[("P-E-E", "S5")].modules))

    def test_case_vide_si_non_inscrit(self):
        l = [x for x in ln.construire_listes(self.s, "Automne") if x.semestre == "S5"][0]
        self.assertTrue(all(g >= 1 for g in l.lignes[0]["groupes"].values()))
        # le parcours E n'a pas de module du parcours P
        self.assertTrue(all(c.endswith("-E") for c in l.lignes[0]["groupes"]))

    def test_nombre_de_groupes(self):
        l = ln.construire_listes(self.s, "Automne", ["S1"], {"TC-E"}, n_groupes=2)[0]
        eff = l.effectifs()
        self.assertTrue(all(len(v) == 2 and sum(v) == 2 for v in eff.values()))

    def test_zero_groupe_croix(self):
        l = ln.construire_listes(self.s, "Automne", ["S1"], {"TC-E"}, n_groupes=0)[0]
        self.assertEqual(l.n_groupes, 0)
        x = l.lignes[0]
        self.assertTrue(all(l.repere(g) == "X" for g in x["groupes"].values()))
        self.assertEqual(l.repere(None), "")
        self.assertTrue(all(len(v) == 1 and v[0] == 2 for v in l.effectifs().values()))

    def test_colonnes_nom_prenom(self):
        import pandas as pd
        listes = ln.construire_listes(self.s, "Automne", ["S1"], {"TC-E"}, n_groupes=0)
        with tempfile.TemporaryDirectory() as d:
            ln.exporter_listes_excel(listes, os.path.join(d, "a.xlsx"), fusionner=False)
            ln.exporter_listes_excel(listes, os.path.join(d, "b.xlsx"), fusionner=True)
            sep = pd.read_excel(os.path.join(d, "a.xlsx"), sheet_name="TC-E S1")
            fus = pd.read_excel(os.path.join(d, "b.xlsx"), sheet_name="TC-E S1")
            eff = pd.read_excel(os.path.join(d, "a.xlsx"), sheet_name="Effectifs")
        self.assertEqual(list(sep.columns[:3]), ["CNE", "Nom", "Prénom"])
        self.assertEqual(list(fus.columns[:2]), ["CNE", "Nom et prénom"])
        self.assertEqual(sep.iloc[0]["Nom"], "alaoui")
        self.assertEqual(fus.iloc[0]["Nom et prénom"], "alaoui Omar")
        self.assertIn("X", set(sep.iloc[:, 3:].stack()))
        self.assertNotIn("Groupe 1", eff.columns)            # pas de colonnes de groupes avec 0 groupe

    def test_exports(self):
        listes = ln.construire_listes(self.s, "Automne")
        with tempfile.TemporaryDirectory() as d:
            x = ln.exporter_listes_excel(listes, os.path.join(d, "l.xlsx"))
            self.assertGreater(os.path.getsize(x), 1000)
            if reportlab_disponible():
                for fusion in (False, True):
                    p = generer_pdf(listes[0], os.path.join(d, f"l{fusion}.pdf"),
                                    OptionsPDF(arabe=True, etablissement="Faculté", fusionner_nom=fusion))
                    with open(p, "rb") as f:
                        self.assertEqual(f.read(4), b"%PDF")
                zero = ln.construire_listes(self.s, "Automne", ["S1"], {"TC-E"}, n_groupes=0)[0]
                generer_pdf(zero, os.path.join(d, "zero.pdf"), OptionsPDF(arabe=True))


if __name__ == "__main__":
    unittest.main()
