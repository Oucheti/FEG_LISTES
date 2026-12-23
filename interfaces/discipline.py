from services import excel_export
from .resultats import _TableFrame


class ConseilDisciplinaireFrame(_TableFrame):
    titre = "Conseil disciplinaire (CD)"
    sous_titre = "Étudiants ayant la mention CD dans un module."
    fichier = "Etudiants_CD.xlsx"
    mention = "CD"

    def donnees(self):
        return self.session.liste(self.mention)

    def sauver(self, chemin):
        excel_export.exporter_liste(self.session, self.mention, chemin)


class AbsencesFrame(ConseilDisciplinaireFrame):
    titre = "Absences (ABS)"
    sous_titre = "Étudiants ayant la mention ABS dans un module."
    fichier = "Etudiants_ABS.xlsx"
    mention = "ABS"
