"""Configuration et règles métier (modifiables) de l'application."""
import os
import sys

APP_NAME = "Gestion des examens - Licence"

if getattr(sys, "frozen", False):          # exécutable PyInstaller
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

EXPORT_DIR = os.path.join(BASE_DIR, "exports")
DB_PATH = os.path.join(BASE_DIR, "gestion_examens.db")

# --- Structure de la licence -------------------------------------------------
SEMESTRES = ["S1", "S2", "S3", "S4", "S5", "S6"]
ANNEES = {1: ("S1", "S2"), 2: ("S3", "S4"), 3: ("S5", "S6")}
PERIODES = {"Automne": ["S1", "S3", "S5"], "Printemps": ["S2", "S4", "S6"]}

# --- Règles de validation ----------------------------------------------------
NB_MODULES = 7                  # modules proposés par étudiant et par période
SEUIL_VALIDATION = 10.0         # note / moyenne >= 10  -> validé
SEUIL_ELIMINATOIRE = 5.0        # note < 5 -> éliminatoire (non compensable)
MENTIONS_ELIMINATOIRES = ("ABS", "CD")
MENTION_COMPTE_ZERO = True      # ABS / CD comptent 0 dans la moyenne du semestre
ARRONDI_DECISIONS = 2           # les moyennes sont arrondies à 2 décimales avant décision
AJOUT_UNITE_MAX = 2             # "Ajout de l'unité" si il reste 1 ou 2 modules après les 7

# --- Troncs communs et parcours de spécialisation (S5 / S6) -----------------
TRONCS = {"E": "Économie", "G": "Gestion"}
# (mot-clé sans accents/minuscules trouvé dans la filière, tronc, suffixe du parcours)
# Le premier mot-clé trouvé gagne ; suffixe None = étudiant encore en tronc commun.
FILIERES = [("econometrie", "E", "E"), ("politiques", "E", "P"),
            ("marketing", "G", "CM"), ("comptabilite", "G", "CFF"),
            ("gestion", "G", None), ("economie", "E", None)]
# parcours proposés après chaque tronc commun : (suffixe des codes S5/S6, intitulé)
PARCOURS = {"E": [("E", "Econométrie"), ("P", "Politiques économiques")],
            "G": [("CM", "Commerce et Marketing"), ("CFF", "Comptabilité Finance Fiscalité")]}

# --- Réglages par défaut du formulaire de choix de spécialité ---------------
SETTINGS_PATH = os.path.join(BASE_DIR, "reglages.json")
