"""Génération des listes nominatives provisoires en PDF (A4 paysage, tableau à 7 modules)."""
import datetime
import os
import re
from dataclasses import dataclass

from .listes_nominatives import ListeNominative, masquer_cne

TEAL = "#0e7490"
TEAL_CLAIR = "#e0f2f7"
LIGNE = "#b7d3db"
ORANGE = "#f59e0b"
ORANGE_CLAIR = "#fff4e0"

SESSION_AR = {"Automne": "الدورة الخريفية", "Printemps": "الدورة الربيعية"}
SESSION_FR = {"Automne": "Session d'automne", "Printemps": "Session de printemps"}
SEM_AR = {"S1": "السداسي الأول", "S2": "السداسي الثاني", "S3": "السداسي الثالث",
          "S4": "السداسي الرابع", "S5": "السداسي الخامس", "S6": "السداسي السادس"}
RE_ARABE = re.compile(r"[\u0600-\u06FF]")


@dataclass
class OptionsPDF:
    masquer_cne: bool = True
    arabe: bool = False
    etablissement: str = ""
    annee: str = "2026-2027"
    logo: str = ""
    fusionner_nom: bool = False      # True : une seule colonne « Nom et prénom »


def reportlab_disponible() -> bool:
    try:
        import reportlab  # noqa: F401
        return True
    except ImportError:
        return False


def arabe_disponible() -> bool:
    try:
        import arabic_reshaper  # noqa: F401
        from bidi.algorithm import get_display  # noqa: F401
        return trouver_polices() is not None
    except ImportError:
        return False


def trouver_polices():
    """(normale, grasse) : police TrueType compatible arabe (Arial sous Windows, DejaVu sous Linux)."""
    win = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    candidats = [
        (os.path.join(win, "arial.ttf"), os.path.join(win, "arialbd.ttf")),
        ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
        ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/usr/share/fonts/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),
    ]
    for normal, gras in candidats:
        if os.path.exists(normal) and os.path.exists(gras):
            return normal, gras
    return None


def _ar(texte: str) -> str:
    """Texte arabe prêt à dessiner (lettres liées, ordre visuel) ; les nombres restent lisibles."""
    import arabic_reshaper
    from bidi.algorithm import get_display
    texte = re.sub(r"(\d+(?:[-/]\d+)*)", "\u200e\\1\u200e", texte)
    return get_display(arabic_reshaper.reshape(texte)).replace("\u200e", "")


def _liste_nombres(n: int, sep_fr: str, sep_ar: str):
    nums = list(range(1, n + 1))
    if n == 1:
        return "1", "1"
    return (", ".join(map(str, nums[:-1])) + f" {sep_fr} {nums[-1]}",
            f" {sep_ar} ".join(map(str, nums)))


def generer_pdf(liste: ListeNominative, chemin: str, opt: OptionsPDF) -> str:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.utils import simpleSplit
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Table, TableStyle

    polices = trouver_polices()
    if polices:
        for nom, f in (("LN", polices[0]), ("LN-B", polices[1])):
            if nom not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(nom, f))
        fr, fb = "LN", "LN-B"
    else:
        fr, fb = "Helvetica", "Helvetica-Bold"
    arabe = bool(opt.arabe and arabe_disponible())

    W, H = landscape(A4)
    M = 28
    n = len(liste.modules)
    w_cne, w_nom, w_pre = 82, 132, 96
    w_info = w_cne + w_nom + w_pre
    w_mod = (W - 2 * M - w_info) / n
    num = liste.semestre[1]

    # ---- textes de l'en-tête
    titre_fr = f"Listes nominatives provisoires - {SESSION_FR[liste.periode]} - Année universitaire {opt.annee}"
    filiere_fr = f"{liste.titre} : Semestre {num} ({liste.semestre})"
    lignes_bandeau = []
    if arabe:
        lignes_bandeau.append((_ar(f"اللوائح الاسمية المؤقتة - {SESSION_AR[liste.periode]}، "
                                   f"الموسم الجامعي {opt.annee}"), fb, 13))
    lignes_bandeau.append((titre_fr, fb, 10.5 if arabe else 12))
    lignes_bandeau.append((filiere_fr + (f"  |  {_ar(SEM_AR[liste.semestre])}" if arabe else ""), fb, 11))

    if liste.n_groupes == 0:
        note_fr = ("Une croix (X) indique que l'étudiant(e) est inscrit(e) au module. "
                   "Une case vide indique que l'étudiant(e) n'y est pas inscrit(e).")
        note_ar = ("تدل العلامة (X) على تسجيل الطالب(ة) في الوحدة، "
                   "في حين تدل الخانة الفارغة على عدم تسجيله(ا) في تلك الوحدة.")
    else:
        nombres_fr, nombres_ar = _liste_nombres(liste.n_groupes, "ou", "أو")
        note_fr = (f"Chaque étudiant(e) est inscrit(e) au module correspondant au numéro de son groupe "
                   f"({nombres_fr}). Une case vide indique que l'étudiant(e) n'y est pas inscrit(e).")
        note_ar = (f"يعتبر كل طالب(ة) مسجلا(ة) في الوحدة التي يظهر أمامها رقم الفوج ({nombres_ar})، "
                   "في حين تدل الخانة الفارغة على عدم تسجيله(ا) في تلك الوحدة.")

    date_txt = datetime.date.today().strftime("%d/%m/%Y")
    etab = opt.etablissement.strip()
    if etab and RE_ARABE.search(etab):
        etab = _ar(etab) if arabe_disponible() else etab

    # ---- en-tête dessiné sur chaque page
    def entete(c, doc):
        c.saveState()
        c.setFont(fr, 9)
        c.setFillColor(colors.HexColor("#1d4ed8"))
        c.drawRightString(W - M, H - 20, date_txt)
        if opt.logo and os.path.exists(opt.logo):
            try:
                c.drawImage(opt.logo, W - M - 120, H - 80, width=120, height=56,
                            preserveAspectRatio=True, anchor="ne", mask="auto")
            except Exception:
                pass
        if etab:
            c.setFillColor(colors.HexColor(TEAL))
            c.setFont(fb, 14)
            c.drawCentredString(W / 2, H - 52, etab)
        h_band = 58
        top = H - 88
        c.setFillColor(colors.HexColor(TEAL))
        c.rect(M, top - h_band, W - 2 * M, h_band, stroke=0, fill=1)
        c.setFillColor(colors.HexColor(ORANGE))
        c.rect(M, top - h_band - 4, W - 2 * M, 3, stroke=0, fill=1)
        c.setFillColor(colors.white)
        k = len(lignes_bandeau)
        pas = h_band / (k + 0.35)
        for i, (txt, f, sz) in enumerate(lignes_bandeau):
            c.setFont(f, sz)
            c.drawCentredString(W / 2, top - (i + 1) * pas + 2, txt)
        # cadre d'information + en-tête des modules
        y_info_top = top - h_band - 12
        h_info = 64
        c.setFillColor(colors.HexColor(ORANGE_CLAIR))
        c.setStrokeColor(colors.HexColor(ORANGE))
        c.rect(M, y_info_top - h_info, w_info - 4, h_info, stroke=1, fill=1)
        c.setFillColor(colors.HexColor("#333333"))
        y = y_info_top - 11
        if arabe:
            morceaux = note_ar.split("،")
            segments = [(morceaux[0] + "،").strip()] + [m.strip() for m in morceaux[1:] if m.strip()]
            taille = 7.0
            while taille > 5.5 and max(pdfmetrics.stringWidth(sg, fr, taille) for sg in segments) > w_info - 24:
                taille -= 0.25
            c.setFont(fr, taille)
            for sg in segments:
                c.drawRightString(M + w_info - 12, y, _ar(sg))
                y -= 9
            y -= 3
        c.setFont(fr, 7)
        for ligne in simpleSplit(note_fr, fr, 7, w_info - 20)[:4]:
            c.drawCentredString(M + (w_info - 4) / 2, y, ligne)
            y -= 9
        for i, m in enumerate(liste.modules):
            x = M + w_info + i * w_mod
            c.setFillColor(colors.white)
            c.setStrokeColor(colors.HexColor(LIGNE))
            c.rect(x, y_info_top - 22, w_mod, 22, stroke=1, fill=1)
            c.setFillColor(colors.HexColor("#0b3b4a"))
            c.setFont(fb, 8.5)
            c.drawCentredString(x + w_mod / 2, y_info_top - 15, m.code)
            c.setFillColor(colors.HexColor(TEAL_CLAIR))
            c.rect(x, y_info_top - h_info, w_mod, h_info - 22, stroke=1, fill=1)
            c.setFillColor(colors.HexColor("#1b2430"))
            c.setFont(fr, 6.3)
            yy = y_info_top - 31
            for ligne in simpleSplit(m.nom, fr, 6.3, w_mod - 6)[:4]:
                c.drawCentredString(x + w_mod / 2, yy, ligne)
                yy -= 7.5
        c.restoreState()

    class CanvasNumerote(rl_canvas.Canvas):
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            self._etats = []

        def showPage(self):
            self._etats.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total = len(self._etats)
            for etat in self._etats:
                self.__dict__.update(etat)
                self.setFont(fr, 9)
                self.setFillColor(colors.HexColor(TEAL))
                self.drawCentredString(W / 2, 18, f"Page {self._pageNumber} / {total}")
                super().showPage()
            super().save()

    # ---- tableau
    fusion = opt.fusionner_nom
    n_id = 2 if fusion else 3                      # colonnes d'identité avant les modules
    entete_tab = (["CNE", "Nom et prénom"] if fusion else ["CNE", "Nom", "Prénom"]) \
        + [m.code for m in liste.modules]
    data = [entete_tab]
    for x in liste.lignes:
        cne = masquer_cne(x["cne"]) if opt.masquer_cne else x["cne"]
        ident = [cne, f"{x['nom']} {x['prenom']}".strip()] if fusion else [cne, x["nom"], x["prenom"]]
        data.append(ident + [liste.repere(x["groupes"].get(m.code)) for m in liste.modules])
    largeurs = ([w_cne, w_nom + w_pre] if fusion else [w_cne, w_nom, w_pre]) + [w_mod] * n
    table = Table(data, colWidths=largeurs, rowHeights=[20] + [19] * (len(data) - 1), repeatRows=1)
    style = [
        ("FONTNAME", (0, 0), (-1, 0), fb), ("FONTSIZE", (0, 0), (-1, 0), 8.5),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(TEAL)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 1), (-1, -1), fr), ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"), ("ALIGN", (n_id, 1), (-1, -1), "CENTER"),
        ("ALIGN", (0, 1), (0, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(LIGNE)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f9fb")]),
        ("LEFTPADDING", (1, 1), (n_id - 1, -1), 6),
    ]
    if liste.n_groupes == 0:                       # croix : plus grandes et en gras
        style += [("FONTNAME", (n_id, 1), (-1, -1), fb), ("FONTSIZE", (n_id, 1), (-1, -1), 11),
                  ("TEXTCOLOR", (n_id, 1), (-1, -1), colors.HexColor("#0b3b4a"))]
    table.setStyle(TableStyle(style))

    os.makedirs(os.path.dirname(os.path.abspath(chemin)), exist_ok=True)
    doc = BaseDocTemplate(chemin, pagesize=landscape(A4), leftMargin=M, rightMargin=M,
                          topMargin=M, bottomMargin=34, title=f"{liste.titre} - {liste.semestre}")
    haut_frame = H - (88 + 58 + 12 + 64 + 10)          # sous l'en-tête
    frame = Frame(M, 34, W - 2 * M, haut_frame - 34, leftPadding=0, rightPadding=0,
                  topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="liste", frames=[frame], onPage=entete)])
    doc.build([table], canvasmaker=CanvasNumerote)
    return chemin
