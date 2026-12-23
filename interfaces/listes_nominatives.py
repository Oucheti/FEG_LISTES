"""Fenêtre de création des listes nominatives provisoires (PDF et/ou Excel)."""
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import config
from services import listes_nominatives as ln
from services import pdf_listes, reglages


class ListesNominativesDialog(tk.Toplevel):
    def __init__(self, master, session):
        super().__init__(master)
        self.session = session
        self.title("Créer les listes nominatives provisoires")
        self.geometry("660x780")
        self.transient(master)
        r = reglages.charger()

        corps = ttk.Frame(self, padding=12)
        corps.pack(fill="both", expand=True)
        ttk.Label(corps, text="Listes nominatives : étudiants inscrits par module, avec numéro de groupe",
                  font=("Segoe UI", 11, "bold"), wraplength=600).pack(anchor="w")

        # période et semestres
        cadre = ttk.LabelFrame(corps, text="Période et semestres", padding=8)
        cadre.pack(fill="x", pady=6)
        self.periode = tk.StringVar(value="Automne")
        for txt, val in (("Automne (S1, S3, S5)", "Automne"), ("Printemps (S2, S4, S6)", "Printemps")):
            ttk.Radiobutton(cadre, text=txt, value=val, variable=self.periode,
                            command=self._maj_semestres).pack(side="left", padx=6)
        self.vars_sem = {s: tk.BooleanVar(value=True) for s in config.SEMESTRES}
        ligne = ttk.Frame(corps)
        ligne.pack(fill="x")
        self.cases_sem = {}
        for s in config.SEMESTRES:
            cb = ttk.Checkbutton(ligne, text=s, variable=self.vars_sem[s])
            self.cases_sem[s] = cb
        self._maj_semestres()

        # filières
        cadre = ttk.LabelFrame(corps, text="Filières (tronc commun pour S1-S4, parcours pour S5-S6)", padding=8)
        cadre.pack(fill="x", pady=6)
        self.vars_cat = {}
        for i, cat in enumerate(ln.categories()):
            v = tk.BooleanVar(value=True)
            self.vars_cat[cat.cle] = v
            ttk.Checkbutton(cadre, text=cat.titre, variable=v).grid(row=i // 2, column=i % 2,
                                                                   sticky="w", padx=8, pady=1)

        # options
        cadre = ttk.LabelFrame(corps, text="Options", padding=8)
        cadre.pack(fill="x", pady=6)
        ttk.Label(cadre, text="Nombre de groupes :").grid(row=0, column=0, sticky="w")
        self.groupes = tk.IntVar(value=int(r.get("groupes", 3)))
        ttk.Spinbox(cadre, from_=0, to=12, width=5, textvariable=self.groupes).grid(row=0, column=1, sticky="w", padx=6)
        self.masquer = tk.BooleanVar(value=True)
        ttk.Checkbutton(cadre, text="Masquer le CNE (ex. M14****502)", variable=self.masquer).grid(
            row=0, column=2, sticky="w", padx=12)
        ttk.Label(cadre, text="(0 groupe = une croix X par module)").grid(row=0, column=3, sticky="w")
        self.fusion = tk.BooleanVar(value=bool(r.get("fusion_nom", False)))
        ttk.Checkbutton(cadre, text="Nom et prénom dans une seule colonne (sinon 2 colonnes séparées)",
                        variable=self.fusion).grid(row=1, column=0, columnspan=4, sticky="w", pady=2)
        self.arabe = tk.BooleanVar(value=pdf_listes.arabe_disponible())
        cb = ttk.Checkbutton(cadre, text="En-tête en arabe", variable=self.arabe)
        cb.grid(row=2, column=0, columnspan=2, sticky="w", pady=2)
        if not pdf_listes.arabe_disponible():
            self.arabe.set(False)
            cb.state(["disabled"])
            ttk.Label(cadre, text="(pip install arabic-reshaper python-bidi)").grid(row=2, column=2, sticky="w")
        self.v_etab = tk.StringVar(value=r.get("etablissement", ""))
        self.v_annee = tk.StringVar(value=r.get("annee", "2026-2027"))
        self.v_logo = tk.StringVar(value=r.get("logo", ""))
        ttk.Label(cadre, text="Établissement :").grid(row=3, column=0, sticky="w", pady=2)
        ttk.Entry(cadre, textvariable=self.v_etab, width=58).grid(row=3, column=1, columnspan=3, sticky="w", padx=6)
        ttk.Label(cadre, text="Année universitaire :").grid(row=4, column=0, sticky="w", pady=2)
        ttk.Entry(cadre, textvariable=self.v_annee, width=12).grid(row=4, column=1, sticky="w", padx=6)
        ttk.Label(cadre, text="Logo (facultatif) :").grid(row=5, column=0, sticky="w", pady=2)
        ttk.Entry(cadre, textvariable=self.v_logo, width=46).grid(row=5, column=1, columnspan=2, sticky="w", padx=6)
        ttk.Button(cadre, text="Parcourir…", command=self._choisir_logo).grid(row=5, column=3, sticky="w")

        # formats et dossier
        cadre = ttk.LabelFrame(corps, text="Fichiers à créer", padding=8)
        cadre.pack(fill="x", pady=6)
        self.fmt_pdf = tk.BooleanVar(value=pdf_listes.reportlab_disponible())
        self.fmt_xls = tk.BooleanVar(value=True)
        cpdf = ttk.Checkbutton(cadre, text="PDF (un fichier par liste)", variable=self.fmt_pdf)
        cpdf.grid(row=0, column=0, sticky="w")
        if not pdf_listes.reportlab_disponible():
            self.fmt_pdf.set(False)
            cpdf.state(["disabled"])
            ttk.Label(cadre, text="(pip install reportlab)").grid(row=0, column=1, sticky="w")
        ttk.Checkbutton(cadre, text="Excel (toutes les listes + effectifs par groupe)",
                        variable=self.fmt_xls).grid(row=0, column=2, sticky="w", padx=12)
        self.dossier = tk.StringVar(value=config.EXPORT_DIR)
        ttk.Label(cadre, text="Dossier :").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(cadre, textvariable=self.dossier, width=50).grid(row=1, column=1, columnspan=2, sticky="w")
        ttk.Button(cadre, text="Parcourir…", command=self._choisir_dossier).grid(row=1, column=3, padx=6)

        ttk.Button(corps, text="Créer les listes", command=self.creer).pack(pady=8)
        self.resultat = tk.Text(corps, height=9, state="disabled", wrap="word")
        self.resultat.pack(fill="both", expand=True)

    # --- utilitaires
    def _maj_semestres(self):
        p = self.periode.get()
        for i, s in enumerate(config.SEMESTRES):
            c = self.cases_sem[s]
            if s in config.PERIODES[p]:
                c.pack(side="left", padx=8)
                self.vars_sem[s].set(True)
            else:
                c.pack_forget()
                self.vars_sem[s].set(False)

    def _choisir_logo(self):
        f = filedialog.askopenfilename(title="Logo", filetypes=[("Images", "*.png *.jpg *.jpeg")])
        if f:
            self.v_logo.set(f)

    def _choisir_dossier(self):
        d = filedialog.askdirectory(title="Dossier de destination", initialdir=self.dossier.get())
        if d:
            self.dossier.set(d)

    def _ecrire(self, texte):
        self.resultat.config(state="normal")
        self.resultat.insert("end", texte + "\n")
        self.resultat.config(state="disabled")
        self.resultat.see("end")
        self.update_idletasks()

    # --- création
    def creer(self):
        semestres = [s for s, v in self.vars_sem.items() if v.get()]
        cles = {k for k, v in self.vars_cat.items() if v.get()}
        if not semestres or not cles:
            messagebox.showwarning("Listes", "Choisissez au moins un semestre et une filière.", parent=self)
            return
        if not (self.fmt_pdf.get() or self.fmt_xls.get()):
            messagebox.showwarning("Listes", "Choisissez au moins un format (PDF ou Excel).", parent=self)
            return
        try:
            n = int(self.groupes.get())
            if n < 0:
                raise ValueError
        except (tk.TclError, ValueError):
            messagebox.showwarning("Listes", "Nombre de groupes invalide.", parent=self)
            return
        reglages.sauvegarder({"etablissement": self.v_etab.get(), "annee": self.v_annee.get(),
                              "logo": self.v_logo.get(), "groupes": n,
                              "fusion_nom": bool(self.fusion.get())})
        dossier = self.dossier.get()
        self.resultat.config(state="normal")
        self.resultat.delete("1.0", "end")
        self.resultat.config(state="disabled")
        try:
            listes = ln.construire_listes(self.session, self.periode.get(), semestres, cles, n)
            if not listes:
                self._ecrire("Aucune liste : aucun étudiant n'a de module dans ces semestres / filières.")
                return
            os.makedirs(dossier, exist_ok=True)
            opt = pdf_listes.OptionsPDF(self.masquer.get(), self.arabe.get(), self.v_etab.get(),
                                        self.v_annee.get(), self.v_logo.get(), self.fusion.get())
            nb = 0
            for l in listes:
                if self.fmt_pdf.get():
                    pdf_listes.generer_pdf(l, os.path.join(dossier, l.nom_fichier + ".pdf"), opt)
                    nb += 1
                self._ecrire(f"{l.titre} - {l.semestre} : {len(l.lignes)} étudiants"
                             + (f"  ->  {l.nom_fichier}.pdf" if self.fmt_pdf.get() else ""))
            if self.fmt_xls.get():
                chemin = os.path.join(dossier, f"Listes_nominatives_{self.periode.get()}.xlsx")
                ln.exporter_listes_excel(listes, chemin, self.masquer.get(), self.fusion.get())
                self._ecrire(f"Excel : {chemin}")
            self._ecrire(f"\nTerminé : {nb} PDF dans {dossier}")
        except PermissionError:
            messagebox.showerror("Listes", "Impossible d'écrire un fichier (ouvert dans un autre programme ?).",
                                 parent=self)
        except Exception as e:                      # pragma: no cover
            messagebox.showerror("Listes", f"Erreur : {e}", parent=self)
