"""Gestion des examens - Licence.

Interface graphique :  python main.py
Ligne de commande   :  python main.py --import f1.xlsx [f2.xlsx …] --export dossier
"""
import argparse
import sys


def cli(args):
    from services import excel_export
    from services.session import Session
    s = Session()
    r = s.charger_fichiers(args.importer)
    print(f"{len(r.students)} étudiants, {len(r.catalog)} modules.")
    for w in r.warnings:
        print("Avertissement :", w)
    for f in excel_export.exporter_tout(s, args.export):
        print("Créé :", f)


def main():
    p = argparse.ArgumentParser(description="Gestion des examens - Licence")
    p.add_argument("--import", dest="importer", nargs="+", help="fichier(s) Excel des étudiants")
    p.add_argument("--export", help="dossier de destination des exports (mode sans interface)")
    a = p.parse_args()
    if a.importer and a.export:
        cli(a)
        return
    from interfaces.app import App
    App().mainloop()


if __name__ == "__main__":
    sys.exit(main())
