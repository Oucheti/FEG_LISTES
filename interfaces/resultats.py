import tkinter as tk
from tkinter import ttk

from services import excel_export
from .widgets import DataTable, lancer_export

REGLES = ("Règles appliquées : note ≥ 10 = module validé · note < 5, ABS, CD = éliminatoire (non compensable) · "
          "semestre validé si moyenne ≥ 10 sans note éliminatoire (compensation entre modules du même semestre) · "
          "année validée si moyenne annuelle ≥ 10, chaque semestre ≥ 5 et aucune note éliminatoire.")


class _TableFrame(ttk.Frame):
    titre = ""
    sous_titre = ""
    fichier = ""

    def __init__(self, master, session):
        super().__init__(master, padding=12)
        self.session = session
        ttk.Label(self, text=self.titre, font=("Segoe UI", 15, "bold")).pack(anchor="w")
        if self.sous_titre:
            ttk.Label(self, text=self.sous_titre, wraplength=1000, justify="left").pack(anchor="w", pady=4)
        barre = ttk.Frame(self)
        barre.pack(fill="x", pady=4)
        ttk.Button(barre, text="Exporter Excel…", command=self.exporter).pack(side="right")
        self.table = DataTable(self)
        self.table.pack(fill="both", expand=True)

    def donnees(self):
        raise NotImplementedError

    def sauver(self, chemin):
        raise NotImplementedError

    def refresh(self):
        self.table.set_data(self.donnees() if self.session.charge else None)

    def exporter(self):
        if self.session.charge:
            lancer_export(self.sauver, f"Exporter - {self.titre}", self.fichier)


class ResultatsFrame(_TableFrame):
    titre = "Résultats"
    sous_titre = "Moyennes semestrielles et annuelles, résultat de chaque semestre."
    fichier = "Resultats.xlsx"

    def donnees(self):
        return self.session.resultats()

    def sauver(self, chemin):
        excel_export.exporter_resultats(self.session, chemin)


class CompensationFrame(_TableFrame):
    titre = "Compensation - Validation des années"
    sous_titre = REGLES
    fichier = "Validation_Annees.xlsx"

    def donnees(self):
        return self.session.validation_annees()

    def sauver(self, chemin):
        excel_export.exporter_validation(self.session, chemin)
