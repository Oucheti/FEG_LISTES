import tkinter as tk
from tkinter import filedialog, messagebox, ttk


class ImportFrame(ttk.Frame):
    titre = "Importer Excel"

    def __init__(self, master, session, on_loaded):
        super().__init__(master, padding=12)
        self.session, self.on_loaded = session, on_loaded
        ttk.Label(self, text="Importer le fichier Excel des étudiants", font=("Segoe UI", 15, "bold")).pack(anchor="w")
        ttk.Label(self, text="Feuille « Etudiants + notes » : une ligne par étudiant, colonnes de modules "
                             "« S1 - Intitulé (EC11E) », notes, ABS, CD.").pack(anchor="w", pady=(2, 10))
        ttk.Button(self, text="Choisir le(s) fichier(s) Excel et lancer les calculs…",
                   command=self.choisir).pack(anchor="w")
        self.log = tk.Text(self, height=18, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True, pady=10)

    def ecrire(self, texte):
        self.log.config(state="normal")
        self.log.insert("end", texte + "\n")
        self.log.config(state="disabled")
        self.log.see("end")

    def refresh(self):
        pass

    def choisir(self):
        chemins = filedialog.askopenfilenames(title="Fichier(s) Excel des étudiants (plusieurs possibles)",
                                              filetypes=[("Excel", "*.xlsx *.xlsm")])
        if not chemins:
            return
        chemin = chemins[0] if len(chemins) == 1 else f"{len(chemins)} fichiers"
        self.ecrire(f"Import de {', '.join(chemins)} …")
        self.update_idletasks()
        try:
            r = self.session.charger_fichiers(list(chemins))
        except Exception as e:
            self.ecrire(f"ERREUR : {e}")
            messagebox.showerror("Import", str(e))
            return
        self.ecrire(f"Feuille lue : {r.sheet}")
        self.ecrire(f"{len(r.students)} étudiants, {len(r.catalog)} modules détectés.")
        for w in r.warnings[:20]:
            self.ecrire(f"Avertissement : {w}")
        self.ecrire("Calculs terminés (modules, compensations, plannings).")
        self.on_loaded(chemin)
