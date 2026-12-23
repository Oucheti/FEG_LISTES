import tkinter as tk
from tkinter import messagebox, ttk

import pandas as pd

from services import excel_export
from .listes_nominatives import ListesNominativesDialog
from .widgets import DataTable, lancer_export


class EtudiantsFrame(ttk.Frame):
    titre = "Fiche étudiant"

    def __init__(self, master, session):
        super().__init__(master, padding=12)
        self.session = session
        ttk.Label(self, text="Consultation des modules d'examen", font=("Segoe UI", 15, "bold")).pack(anchor="w")
        barre = ttk.Frame(self)
        barre.pack(fill="x", pady=(6, 0))
        ttk.Button(barre, text="Créer les listes nominatives (PDF / Excel)…",
                   command=self.ouvrir_listes).pack(side="left")
        panneau = ttk.PanedWindow(self, orient="horizontal")
        panneau.pack(fill="both", expand=True, pady=8)
        gauche = ttk.Frame(panneau)
        self.liste = DataTable(gauche, hauteur=22)
        self.liste.pack(fill="both", expand=True)
        self.liste.tree.bind("<<TreeviewSelect>>", self.choisir)
        droite = ttk.Frame(panneau)
        self.lbl_fiche = ttk.Label(droite, text="Sélectionnez un étudiant.", font=("Segoe UI", 11, "bold"),
                                   justify="left")
        self.lbl_fiche.pack(anchor="w")
        self.notes = DataTable(droite, avec_recherche=False, hauteur=10)
        self.notes.pack(fill="both", expand=True, pady=4)
        ttk.Label(droite, text="Modules d'examen 2026-27", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.exam = DataTable(droite, avec_recherche=False, hauteur=8)
        self.exam.pack(fill="both", expand=True, pady=4)
        ttk.Button(droite, text="Exporter la fiche Excel…", command=self.exporter).pack(anchor="e")
        panneau.add(gauche, weight=1)
        panneau.add(droite, weight=2)
        self.code = None

    def ouvrir_listes(self):
        if not self.session.charge:
            messagebox.showwarning("Listes", "Importez d'abord un fichier Excel.")
            return
        ListesNominativesDialog(self.winfo_toplevel(), self.session)

    def refresh(self):
        if not self.session.charge:
            self.liste.set_data(None)
            return
        df = pd.DataFrame([{"Code": s.code, "Nom et prénom": s.nom, "Filière": s.filiere}
                           for s in self.session.students])
        self.liste.set_data(df)

    def choisir(self, _=None):
        sel = self.liste.selection()
        if not sel:
            return
        self.code = sel["Code"]
        s = self.session.etudiant(self.code)
        self.lbl_fiche.config(text=f"{s.nom}\nCode (CNE) : {s.code}  |  {s.filiere}  |  {s.niveau}")
        self.notes.set_data(self.session.fiche(self.code))
        frames = []
        for p in ("Automne", "Printemps"):
            d = self.session.planning(p).detail
            frames.append(d[d["Code étudiant"] == self.code][["Période", "Semestre", "Code module",
                                                               "Intitulé", "Type"]])
        self.exam.set_data(pd.concat(frames, ignore_index=True))

    def exporter(self):
        if not self.code:
            messagebox.showwarning("Fiche", "Sélectionnez d'abord un étudiant.")
            return
        lancer_export(lambda c: excel_export.exporter_fiche(self.session, self.code, c),
                      "Exporter la fiche étudiant", f"Fiche_{self.code}.xlsx")
