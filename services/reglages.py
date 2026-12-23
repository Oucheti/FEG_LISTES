"""Réglages du formulaire de choix (enregistrés dans reglages.json)."""
import json
import os

import config

DEFAUT = {"lien": "", "email": "", "endpoint": "", "date_limite": "",
          "etablissement": "", "annee": "2026-2027", "logo": "", "groupes": 3, "fusion_nom": False}


def charger() -> dict:
    try:
        with open(config.SETTINGS_PATH, encoding="utf-8") as f:
            return {**DEFAUT, **json.load(f)}
    except (OSError, ValueError):
        return dict(DEFAUT)


def sauvegarder(valeurs: dict):
    """Fusionne avec les réglages existants (chaque écran n'enregistre que ses propres champs)."""
    actuel = charger()
    actuel.update({k: v for k, v in valeurs.items() if k in DEFAUT})
    try:
        with open(config.SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(actuel, f, ensure_ascii=False, indent=2)
    except OSError:
        pass
