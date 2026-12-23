import tkinter as tk
from tkinter import ttk

from services import excel_export
from services.planning_service import AJOUT
from .widgets import DataTable, lancer_export


class PlanningFrame(ttk.Frame):
    periode = ""
    semestres_txt = ""
    fichier = ""

    def __init__(self, master, session):
        super().__init__(master, padding=12)
        self.session = session
        self.titre = f"Planning {self.periode.lower()}"
        ttk.Label(self, text=f"Planning {self.periode.lower()} ({self.semestres_txt})",
                  font=("Segoe UI", 15, "bold")).pack(anchor="w")
        barre = ttk.Frame(self)
        barre.pack(fill="x", pady=8)
        ttk.Button(barre, text=f"Afficher les modules d'{self.periode.lower()}"
                   if self.periode == "Automne" else f"Afficher les modules de {self.periode.lower()}",
                   command=self.afficher).pack(side="left")
        self.vue = tk.StringVar(value="etudiant")
        for txt, val in (("Par étudiant", "etudiant"), ("Détail", "detail"),
                         ("Par module", "module"), ("Ajout de l'unité", "ajout")):
            ttk.Radiobutton(barre, text=txt, value=val, variable=self.vue,
                            command=self.afficher).pack(side="left", padx=6)
        ttk.Button(barre, text="Exporter Excel…", command=self.exporter).pack(side="right")
        self.table = DataTable(self)
        self.table.pack(fill="both", expand=True)

    def refresh(self):
        self.table.set_data(None)

    def afficher(self):
        if not self.session.charge:
            from tkinter import messagebox
            messagebox.showwarning("Planning", "Importez d'abord un fichier Excel.")
            return
        p = self.session.planning(self.periode)
        df = {"etudiant": p.par_etudiant, "detail": p.detail, "module": p.par_module,
              "ajout": p.ajout_unite}[self.vue.get()]
        self.table.set_data(df)

    def exporter(self):
        if not self.session.charge:
            return
        lancer_export(lambda c: excel_export.exporter_planning(self.session, self.periode, c),
                      f"Exporter le planning {self.periode.lower()}", self.fichier)
