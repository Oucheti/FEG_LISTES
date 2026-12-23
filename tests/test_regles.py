"""Tests des exemples de la spécification (sections 2 à 5)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.compensation_service import evaluer_etudiant
from services.models import ModuleInfo, Student
from services.planning_service import AJOUT, modules_a_passer


def catalogue():
    cat = {}
    for sem, pref in (("S1", "1"), ("S2", "2"), ("S3", "3"), ("S4", "4"), ("S5", "5"), ("S6", "6")):
        for i in range(1, 8):
            code = f"EC{pref}{i}E"
            cat[code] = ModuleInfo(code, sem, i, code)
    return cat


CAT = catalogue()


def etudiant(valides=(), notes=None, suffixe="E"):
    """Étudiant dont les modules `valides` ont 15 ; `notes` = {code: note} complète/écrase."""
    g = {c: None for c in CAT}
    for c in valides:
        g[c] = 15.0
    g.update(notes or {})
    return Student(code="T1", nom="Test", suffixe=suffixe, grades=g)


def planning(s, periode="Automne"):
    ev = evaluer_etudiant(s, CAT)
    n, a, _ = modules_a_passer(s, ev, CAT, periode)
    return [m.code for m in n], [m.code for m in a]


class Progression(unittest.TestCase):
    def test_2_1_nouvel_etudiant(self):
        n, a = planning(etudiant())
        self.assertEqual(n, [f"EC1{i}E" for i in range(1, 8)])
        self.assertEqual(a, [])

    def test_2_2_passage_1ere_2eme(self):
        n, a = planning(etudiant(["EC11E", "EC12E", "EC13E"]))
        self.assertEqual(n, ["EC14E", "EC15E", "EC16E", "EC17E", "EC31E", "EC32E", "EC33E"])

    def test_2_3_passage_2eme_3eme(self):
        s = etudiant(["EC11E", "EC12E", "EC13E", "EC14E", "EC15E", "EC31E", "EC32E"])
        n, a = planning(s)
        self.assertEqual(n, ["EC16E", "EC17E", "EC33E", "EC34E", "EC35E", "EC36E", "EC37E"])

    def test_2_4_ajout_S5(self):
        v = [f"EC1{i}E" for i in range(1, 7)] + ["EC31E", "EC32E", "EC33E", "EC34E", "EC35E"]
        n, a = planning(etudiant(v))
        self.assertEqual(n, ["EC17E", "EC36E", "EC37E", "EC51E", "EC52E", "EC53E", "EC54E"])

    def test_2_5_ajout_unite_un_module(self):
        v = [f"EC1{i}E" for i in range(1, 7)] + [f"EC3{i}E" for i in range(1, 6)] + ["EC51E", "EC52E"]
        n, a = planning(etudiant(v))
        self.assertEqual(len(n), 7)
        self.assertEqual(a, ["EC57E"])      # 8 modules au total

    def test_ajout_unite_deux_modules(self):
        v = [f"EC1{i}E" for i in range(1, 7)] + [f"EC3{i}E" for i in range(1, 6)] + ["EC51E"]
        n, a = planning(etudiant(v))
        self.assertEqual(len(n) + len(a), 9)
        self.assertEqual(a, ["EC56E", "EC57E"])

    def test_equivalence_cas_reel_aajli(self):
        # S1 : 5, 5, 17, 5, 7, 11, 10 -> validés EC13E, EC16E, EC17E ; S3 sans notes.
        # À passer : les 4 modules S1 non validés + les ÉQUIVALENTS S3 des modules validés
        # (EC13E->EC33E, EC16E->EC36E, EC17E->EC37E), pas EC31E/EC32E/EC34E/EC35E.
        s = etudiant(notes=sem_notes("S1", [5.0, 5.0, 17.0, 5.0, 7.0, 11.0, 10.0]))
        n, a = planning(s)
        self.assertEqual(n, ["EC11E", "EC12E", "EC14E", "EC15E", "EC33E", "EC36E", "EC37E"])
        self.assertEqual(a, [])

    def test_equivalence_semestre_pair(self):
        s = etudiant(notes=sem_notes("S2", [12.0, 4.0, 12.0, 12.0, 12.0, 12.0, 12.0]))
        n, a = planning(s, "Printemps")
        # EC22E (4) reste ; EC21E, EC23E... validés -> équivalents S4 : EC41E, EC43E... (6 modules)
        self.assertEqual(n, ["EC22E", "EC41E", "EC43E", "EC44E", "EC45E", "EC46E", "EC47E"])

    def test_pas_ajout_si_plus_de_deux(self):
        v = [f"EC1{i}E" for i in range(1, 7)] + [f"EC3{i}E" for i in range(1, 6)]
        n, a = planning(etudiant(v))
        self.assertEqual(a, [])


def sem_notes(sem, notes):
    return {f"EC{sem[1]}{i}E": n for i, n in enumerate(notes, 1)}


class Compensation(unittest.TestCase):
    def test_3_1_notes_inchangees_et_compensation_module(self):
        s = etudiant(notes=sem_notes("S1", [15.0, 10.0, 5.0, 12.0, 10.0, 9.0, 9.0]))
        ev = evaluer_etudiant(s, CAT)
        self.assertEqual(ev.semestres["S1"].moyenne, 10.0)
        self.assertTrue(ev.semestres["S1"].valide)
        self.assertEqual(s.grades["EC13E"], 5.0)               # note intacte
        self.assertEqual(ev.statuts["EC13E"], "Validé (compensation semestre)")

    def test_3_2_note_eliminatoire_bloque(self):
        s = etudiant(notes=sem_notes("S1", [15.0, 10.0, 10.0, 4.0, 10.0, 10.0, 18.0]))
        ev = evaluer_etudiant(s, CAT)
        self.assertFalse(ev.semestres["S1"].valide)
        self.assertEqual(ev.semestres["S1"].resultat, "Note < 5")
        self.assertEqual(ev.statuts["EC14E"], "Éliminatoire")

    def test_eliminatoire_bloque_toute_compensation_du_semestre(self):
        # cas réel M149064502 : moyenne 10.43 mais EC16E = 4 -> semestre non validé,
        # tous les modules < 10 sont non validés (EC12E, EC14E et EC16E)
        notes = sem_notes("S1", [12.0, 7.5, 17.0, 9.0, 12.5, 4.0, 11.0])
        s = etudiant(notes=notes)
        ev = evaluer_etudiant(s, CAT)
        self.assertEqual(ev.semestres["S1"].moyenne, 10.43)
        self.assertFalse(ev.semestres["S1"].valide)
        self.assertEqual(ev.statuts["EC12E"], "Non validé")
        self.assertEqual(ev.statuts["EC14E"], "Non validé")
        self.assertEqual(ev.statuts["EC16E"], "Éliminatoire")
        for c in ("EC11E", "EC13E", "EC15E", "EC17E"):
            self.assertEqual(ev.statuts[c], "Validé")
        n, a, _ = modules_a_passer(s, ev, CAT, "Automne")
        self.assertEqual(n[:3], [CAT["EC12E"], CAT["EC14E"], CAT["EC16E"]])

    def test_abs_et_cd_eliminatoires(self):
        for mention in ("ABS", "CD"):
            s = etudiant(notes=sem_notes("S1", [18.0, 18.0, 18.0, 18.0, 18.0, 18.0, mention]))
            ev = evaluer_etudiant(s, CAT)
            self.assertFalse(ev.semestres["S1"].valide)
            self.assertEqual(ev.statuts["EC17E"], "Éliminatoire")

    def test_4_moyenne_semestre(self):
        s = etudiant(notes=sem_notes("S1", [15.0, 8.0, 5.0, 12.0, 10.0, 9.0, 9.0]))
        ev = evaluer_etudiant(s, CAT)
        self.assertEqual(ev.semestres["S1"].moyenne, 9.71)
        self.assertFalse(ev.semestres["S1"].valide)

    def test_5_1_compensation_annuelle(self):
        n = {**sem_notes("S1", [8.5] * 7), **sem_notes("S2", [12.2] * 7)}
        ev = evaluer_etudiant(etudiant(notes=n), CAT)
        a = ev.annees[1]
        self.assertTrue(a.valide)
        self.assertEqual(a.moyenne, 10.35)
        self.assertEqual(a.statut, "Validée par compensation")
        self.assertEqual(ev.statuts["EC11E"], "Validé (compensation annuelle)")

    def test_5_2_s1_egal_5_valide(self):
        n = {**sem_notes("S1", [5.0] * 7), **sem_notes("S2", [15.0] * 7)}
        self.assertTrue(evaluer_etudiant(etudiant(notes=n), CAT).annees[1].valide)

    def test_5_2_s1_inferieur_5_refuse(self):
        n = {**sem_notes("S1", [4.0] * 7), **sem_notes("S2", [16.0] * 7)}
        a = evaluer_etudiant(etudiant(notes=n), CAT).annees[1]
        self.assertFalse(a.valide)

    def test_pas_de_compensation_entre_semestres_differents_annees(self):
        # S1 faible + S4 fort : pas de lien (S1 est compensé avec S2 uniquement)
        n = {**sem_notes("S1", [8.0] * 7), **sem_notes("S4", [18.0] * 7)}
        self.assertFalse(evaluer_etudiant(etudiant(notes=n), CAT).annees[1].valide)

    def test_note_manquante_pas_de_calcul(self):
        n = sem_notes("S1", [15.0] * 6 + [None])
        ev = evaluer_etudiant(etudiant(notes=n), CAT)
        self.assertIsNone(ev.semestres["S1"].moyenne)
        self.assertEqual(ev.semestres["S1"].resultat, "Module sans note")


if __name__ == "__main__":
    unittest.main()
