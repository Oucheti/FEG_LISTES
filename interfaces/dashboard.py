import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import config
from services import excel_export
from .widgets import MAX_LIGNES  # noqa: F401


class DashboardFrame(ttk.Frame):
    titre = "Tableau de bord"

    def __init__(self, master, session):
        super().__init__(master, padding=12)
        self.session = session
        ttk.Label(self, text="Tableau de bord - Statistiques", font=("Segoe UI", 15, "bold")).pack(anchor="w")
        self.lbl_source = ttk.Label(self, text="Aucun fichier importé.")
        self.lbl_source.pack(anchor="w", pady=(2, 10))
        self.zone = ttk.Frame(self)
        self.zone.pack(fill="both", expand=True)
        ttk.Button(self, text="Exporter tous les fichiers Excel…",
                   command=self.exporter_tout).pack(anchor="w", pady=8)

    def refresh(self):
        for w in self.zone.winfo_children():
            w.destroy()
        if not self.session.charge:
            return
        self.lbl_source.config(text=f"Fichier : {self.session.source}")
        for i, (k, v) in enumerate(self.session.statistiques().items()):
            ttk.Label(self.zone, text=k, font=("Segoe UI", 10)).grid(row=i, column=0, sticky="w", padx=(0, 24))
            ttk.Label(self.zone, text=str(v), font=("Segoe UI", 10, "bold")).grid(row=i, column=1, sticky="e")

    def exporter_tout(self):
        if not self.session.charge:
            messagebox.showwarning("Export", "Importez d'abord un fichier Excel.")
            return
        dossier = filedialog.askdirectory(title="Dossier de destination", initialdir=config.EXPORT_DIR)
        if not dossier:
            return
        try:
            fichiers = excel_export.exporter_tout(self.session, dossier)
            messagebox.showinfo("Export terminé", f"{len(fichiers)} fichiers créés dans :\n{dossier}")
        except Exception as e:
            messagebox.showerror("Export", f"Erreur : {e}")
