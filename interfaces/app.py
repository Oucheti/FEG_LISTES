import os
import tkinter as tk
from tkinter import ttk

import config
from database import database
from services.session import Session

from .dashboard import DashboardFrame
from .discipline import AbsencesFrame, ConseilDisciplinaireFrame
from .etudiants import EtudiantsFrame
from .import_excel import ImportFrame
from .planning_automne import PlanningAutomneFrame
from .planning_printemps import PlanningPrintempsFrame
from .specialite import SpecialiteFrame
from .resultats import CompensationFrame, ResultatsFrame


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(config.APP_NAME)
        self.geometry("1280x740")
        self.minsize(1000, 600)
        self.session = Session()
        ttk.Style(self).theme_use("clam")

        menu = ttk.Frame(self, padding=8)
        menu.pack(side="left", fill="y")
        ttk.Label(menu, text="Gestion des\nexamens", font=("Segoe UI", 14, "bold"),
                  justify="center").pack(pady=(4, 14))
        self.contenu = ttk.Frame(self)
        self.contenu.pack(side="left", fill="both", expand=True)
        self.statut = ttk.Label(self, text="", anchor="w")

        self.frames = {}
        ordre = [("Tableau de bord", DashboardFrame(self.contenu, self.session)),
                 ("Importer Excel", ImportFrame(self.contenu, self.session, self.apres_import)),
                 ("Planning automne", PlanningAutomneFrame(self.contenu, self.session)),
                 ("Planning printemps", PlanningPrintempsFrame(self.contenu, self.session)),
                 ("Résultats", ResultatsFrame(self.contenu, self.session)),
                 ("Compensation", CompensationFrame(self.contenu, self.session)),
                 ("Conseil disciplinaire", ConseilDisciplinaireFrame(self.contenu, self.session)),
                 ("Absences", AbsencesFrame(self.contenu, self.session)),
                 ("Spécialité S5/S6", SpecialiteFrame(self.contenu, self.session, self.sauver_choix)),
                 ("Étudiants", EtudiantsFrame(self.contenu, self.session))]
        for nom, frame in ordre:
            self.frames[nom] = frame
            frame.place(relx=0, rely=0, relwidth=1, relheight=1)
            ttk.Button(menu, text=nom, width=22, command=lambda n=nom: self.afficher(n)).pack(pady=2)
        self.afficher("Importer Excel")
        self.charger_derniere_session()

    def afficher(self, nom):
        frame = self.frames[nom]
        frame.refresh()
        frame.tkraise()

    def sauver_choix(self):
        try:
            database.sauvegarder_choix(self.session.choix)
        except Exception:
            pass

    def apres_import(self, chemin):
        try:
            database.sauvegarder(self.session.students, self.session.catalog, chemin,
                                 self.session.choix)
        except Exception:
            pass                        # la sauvegarde locale est facultative
        self.afficher("Tableau de bord")

    def charger_derniere_session(self):
        try:
            data = database.charger() if os.path.exists(config.DB_PATH) else None
        except Exception:
            data = None
        if data:
            students, catalog, source, choix = data
            self.session.definir_donnees(students, catalog, source, choix)
            self.afficher("Tableau de bord")
