from dataclasses import dataclass, field
from typing import Dict, Optional, Union

Note = Union[float, str, None]   # float, "ABS", "CD" ou None (pas de note)


@dataclass(frozen=True)
class ModuleInfo:
    code: str            # ex. EC11E, EC11G ou EC51E-E, EC51G-CM
    semestre: str        # S1..S6
    ordre: int           # position dans le semestre (1..7)
    nom: str
    suffixe: Optional[str] = None   # parcours (S5/S6) : E, P, CM, CFF ; None = commun
    tronc: Optional[str] = None     # "E" (Économie) ou "G" (Gestion) ; None = tous


@dataclass
class Student:
    code: str                       # CNE
    nom: str = ""
    filiere: str = ""
    niveau: str = ""
    id_etudiant: str = ""
    sexe: str = ""
    suffixe: Optional[str] = None   # parcours S5/S6 : "E", "P", "CM", "CFF" ou None (à choisir)
    grades: Dict[str, Note] = field(default_factory=dict)
    tronc: Optional[str] = None     # "E" ou "G"
    email: str = ""
    parcours_source: str = ""       # "Inscription" (déjà en parcours) | "Choix" | ""
    nom_fr: str = ""                # nom de famille (tri alphabétique des listes)
    prenom_fr: str = ""
