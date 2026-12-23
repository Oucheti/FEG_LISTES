import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import config
from services import excel_export, formulaire, reglages
from .widgets import DataTable, lancer_export


class SpecialiteFrame(ttk.Frame):
    titre = "Spécialité"

    def __init__(self, master, session, on_choix=None):
        super().__init__(master, padding=12)
        self.session, self.on_choix = session, on_choix
        ttk.Label(self, text="Étudiants concernés par les semestres de spécialité (S5 / S6)",
                  font=("Segoe UI", 15, "bold")).pack(anchor="w")
        ttk.Label(self, wraplength=1000, justify="left",
                  text="Un étudiant est concerné dès qu'il doit passer au moins un module de S5 (ou S6), "
                       "même s'il lui reste des modules non validés de S1 à S4. Les modules de spécialité ne "
                       "sont proposés qu'aux étudiants du parcours concerné ; les étudiants encore en tronc "
                       "commun sont « À choisir ».").pack(anchor="w", pady=4)
        barre = ttk.Frame(self)
        barre.pack(fill="x", pady=4)
        for txt, cmd in (("Afficher les étudiants concernés par S5", lambda: self.afficher("S5")),
                         ("Afficher les étudiants concernés par S6", lambda: self.afficher("S6")),
                         ("Afficher les étudiants par parcours", lambda: self.afficher("parcours")),
                         ("Exporter la liste Excel…", self.exporter)):
            ttk.Button(barre, text=txt, command=cmd).pack(side="left", padx=(0, 6))

        choix = ttk.LabelFrame(self, text="Choix de spécialité des étudiants (parcours à choisir)", padding=8)
        choix.pack(fill="x", pady=8)
        r = reglages.charger()
        self.v_lien, self.v_email = tk.StringVar(value=r["lien"]), tk.StringVar(value=r["email"])
        self.v_endpoint, self.v_date = tk.StringVar(value=r["endpoint"]), tk.StringVar(value=r["date_limite"])
        champs = (("Adresse (URL) où le formulaire sera publié :", self.v_lien, 48),
                  ("E-mail de réception des choix :", self.v_email, 30),
                  ("Adresse de collecte (facultatif) :", self.v_endpoint, 30),
                  ("Date limite :", self.v_date, 14))
        for i, (lib, var, larg) in enumerate(champs):
            ttk.Label(choix, text=lib).grid(row=i // 2, column=(i % 2) * 2, sticky="w", padx=4, pady=2)
            ttk.Entry(choix, textvariable=var, width=larg).grid(row=i // 2, column=(i % 2) * 2 + 1,
                                                               sticky="w", padx=4, pady=2)
        b2 = ttk.Frame(choix)
        b2.grid(row=2, column=0, columnspan=4, sticky="w", pady=(6, 0))
        for txt, cmd in (("Créer le formulaire de choix (HTML)…", self.creer_formulaire),
                         ("Exporter la liste à informer + message…", self.exporter_a_informer),
                         ("Importer les choix reçus…", self.importer_choix)):
            ttk.Button(b2, text=txt, command=cmd).pack(side="left", padx=(0, 6))
        self.table = DataTable(self)
        self.table.pack(fill="both", expand=True)
        self.vue = "S5"

    # --- utilitaires
    def _ok(self):
        if not self.session.charge:
            messagebox.showwarning("Spécialité", "Importez d'abord un fichier Excel.")
            return False
        return True

    def _sauver_reglages(self):
        reglages.sauvegarder({"lien": self.v_lien.get(), "email": self.v_email.get(),
                              "endpoint": self.v_endpoint.get(), "date_limite": self.v_date.get()})

    def refresh(self):
        self.table.set_data(None)

    # --- affichage
    def afficher(self, quoi):
        if not self._ok():
            return
        self.vue = quoi
        df = self.session.par_parcours() if quoi == "parcours" else self.session.concernes(quoi)
        self.table.set_data(df)

    def exporter(self):
        if self._ok():
            lancer_export(lambda c: excel_export.exporter_specialite(self.session, c),
                          "Exporter les étudiants de spécialité", "Etudiants_Specialite.xlsx")

    # --- choix de spécialité
    def creer_formulaire(self):
        self._sauver_reglages()
        if not (self.v_email.get().strip() or self.v_endpoint.get().strip()):
            messagebox.showwarning("Formulaire", "Indiquez l'e-mail de réception des choix "
                                                 "(ou une adresse de collecte).")
            return
        lancer_export(lambda c: formulaire.generer_formulaire(
            c, self.v_email.get(), self.v_endpoint.get(), self.v_date.get()),
            "Enregistrer le formulaire", "Formulaire_Choix_Specialite.html")

    def exporter_a_informer(self):
        if not self._ok():
            return
        self._sauver_reglages()
        lancer_export(lambda c: excel_export.exporter_a_informer(
            self.session, c, self.v_lien.get(), self.v_date.get()),
            "Exporter les étudiants à informer", "Etudiants_a_informer.xlsx")

    def importer_choix(self):
        if not self._ok():
            return
        chemin = filedialog.askopenfilename(title="Fichier des choix reçus",
                                            filetypes=[("Excel / CSV", "*.xlsx *.xls *.csv")])
        if not chemin:
            return
        try:
            r = self.session.importer_choix(chemin)
        except Exception as e:
            messagebox.showerror("Choix", str(e))
            return
        if self.on_choix:
            self.on_choix()
        detail = ("\n\n" + "\n".join(r.rejetes[:12]) + ("\n…" if len(r.rejetes) > 12 else "")) if r.rejetes else ""
        messagebox.showinfo("Choix importés", f"{len(r.valides)} choix pris en compte, "
                                              f"{len(r.rejetes)} ligne(s) rejetée(s).{detail}")
        self.afficher("parcours" if self.vue == "parcours" else self.vue)
