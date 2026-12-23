"""Widgets communs : tableau filtrable / triable alimenté par un DataFrame."""
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import pandas as pd

import config
from services.modules_service import sans_accents

MAX_LIGNES = 5000


def demander_export(titre, nom_defaut):
    os.makedirs(config.EXPORT_DIR, exist_ok=True)
    return filedialog.asksaveasfilename(
        title=titre, initialdir=config.EXPORT_DIR, initialfile=nom_defaut,
        defaultextension=".xlsx", filetypes=[("Fichier Excel", "*.xlsx")])


def lancer_export(fonction, titre, nom_defaut):
    """Demande un chemin puis appelle fonction(chemin) ; affiche le résultat."""
    chemin = demander_export(titre, nom_defaut)
    if not chemin:
        return
    try:
        fonction(chemin)
        messagebox.showinfo("Export terminé", f"Fichier créé :\n{chemin}")
    except PermissionError:
        messagebox.showerror("Export", "Impossible d'écrire le fichier (est-il ouvert dans Excel ?).")
    except Exception as e:                       # pragma: no cover
        messagebox.showerror("Export", f"Erreur : {e}")


class DataTable(ttk.Frame):
    def __init__(self, master, avec_recherche=True, hauteur=18):
        super().__init__(master)
        self._df = pd.DataFrame()
        self._vue = pd.DataFrame()
        self._tri = (None, False)
        self.var_recherche = tk.StringVar()
        haut = ttk.Frame(self)
        haut.pack(fill="x", pady=(0, 4))
        if avec_recherche:
            ttk.Label(haut, text="Rechercher (code, nom, module…) :").pack(side="left")
            e = ttk.Entry(haut, textvariable=self.var_recherche, width=36)
            e.pack(side="left", padx=6)
            self.var_recherche.trace_add("write", lambda *_: self._rendre())
        self.lbl_compte = ttk.Label(haut, text="")
        self.lbl_compte.pack(side="right")
        corps = ttk.Frame(self)
        corps.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(corps, show="headings", height=hauteur)
        vs = ttk.Scrollbar(corps, orient="vertical", command=self.tree.yview)
        hs = ttk.Scrollbar(corps, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vs.grid(row=0, column=1, sticky="ns")
        hs.grid(row=1, column=0, sticky="ew")
        corps.rowconfigure(0, weight=1)
        corps.columnconfigure(0, weight=1)

    @property
    def dataframe(self):
        return self._df

    def set_data(self, df: pd.DataFrame):
        self._df = df if df is not None else pd.DataFrame()
        self._tri = (None, False)
        cols = list(self._df.columns)
        self.tree["columns"] = cols
        for c in cols:
            self.tree.heading(c, text=c, command=lambda c=c: self._trier(c))
            largeur = max([len(str(c))] + [len(str(v)) for v in self._df[c].head(200)]) if len(self._df) else len(str(c))
            self.tree.column(c, width=min(max(largeur * 8 + 16, 70), 320), anchor="w")
        self._rendre()

    def _trier(self, col):
        asc = not (self._tri[0] == col and not self._tri[1])
        self._tri = (col, not asc)
        self._rendre()

    def _rendre(self):
        df = self._df
        q = sans_accents(self.var_recherche.get().strip())
        if q and len(df):
            texte = df.astype(str).apply(lambda s: s.map(sans_accents)).agg(" ".join, axis=1)
            df = df[texte.str.contains(q, regex=False)]
        col, desc = self._tri
        if col is not None and len(df):
            num = pd.to_numeric(df[col], errors="coerce")
            df = df.iloc[(num if num.notna().sum() > len(df) / 2 else df[col].astype(str)
                          ).sort_values(ascending=not desc, kind="stable").index.map(df.index.get_loc)]
        self._vue = df
        self.tree.delete(*self.tree.get_children())
        for row in df.head(MAX_LIGNES).itertuples(index=False):
            self.tree.insert("", "end", values=["" if (isinstance(v, float) and pd.isna(v)) else v
                                                for v in row])
        extra = f" (affichage limité à {MAX_LIGNES})" if len(df) > MAX_LIGNES else ""
        self.lbl_compte.config(text=f"{len(df)} ligne(s) sur {len(self._df)}{extra}")

    def selection(self):
        sel = self.tree.selection()
        if not sel:
            return None
        return dict(zip(self.tree["columns"], self.tree.item(sel[0], "values")))
