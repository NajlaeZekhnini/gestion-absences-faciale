"""Genere un PDF d'installation a partir d'un module de contenu.

Usage :
  desktop\\.venv\\Scripts\\python.exe docs\\generer_pdf_installation.py                       (journal)
  desktop\\.venv\\Scripts\\python.exe docs\\generer_pdf_installation.py guide_binome_contenu  (guide)
"""
import importlib
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Paragraph, Preformatted, SimpleDocTemplate,
                                Spacer, Table, TableStyle, KeepTogether)

sys.path.insert(0, str(Path(__file__).parent))
C = importlib.import_module(sys.argv[1] if len(sys.argv) > 1 else "journal_contenu")
TITRE, INTRO, ETAT_FINAL, ETAPES, RESTE_A_FAIRE = C.TITRE, C.INTRO, C.ETAT_FINAL, C.ETAPES, C.RESTE_A_FAIRE
SORTIE = getattr(C, "SORTIE", "journal_installation.pdf")
PIED = getattr(C, "PIED", "Journal d'installation — page")
TITRE_TABLEAU = getattr(C, "TITRE_TABLEAU", "Outils de l'environnement" if hasattr(C, "SORTIE") else "État final de l'environnement")
TITRE_FIN = getattr(C, "TITRE_FIN", "Reste à faire (actions manuelles)")

BLEU = colors.HexColor("#1F4E79")
GRIS = colors.HexColor("#F2F5F9")

styles = getSampleStyleSheet()
s_titre = ParagraphStyle("t", parent=styles["Title"], textColor=BLEU, fontSize=20, leading=24)
s_h2 = ParagraphStyle("h2", parent=styles["Heading2"], textColor=BLEU, spaceBefore=12)
s_txt = ParagraphStyle("p", parent=styles["BodyText"], fontSize=10, leading=14)
s_code = ParagraphStyle("c", fontName="Courier", fontSize=8.5, leading=11,
                        backColor=GRIS, borderColor=colors.HexColor("#C9D3E0"),
                        borderWidth=0.5, borderPadding=5, leftIndent=5, rightIndent=5,
                        spaceBefore=4, spaceAfter=8)
s_cell = ParagraphStyle("cell", parent=s_txt, fontSize=9, leading=11)
s_foot = ParagraphStyle("f", parent=s_txt, fontSize=8, textColor=colors.grey, alignment=TA_CENTER)


def table(rows, widths):
    data = [[Paragraph(f"<b>{c}</b>" if i == 0 else c, s_cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLEU),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRIS]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#C9D3E0")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return t


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawCentredString(A4[0] / 2, 1.2 * cm, f"{PIED} {doc.page}")
    canvas.restoreState()


def main():
    out = Path(__file__).with_name(SORTIE)
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=1.8 * cm, bottomMargin=2 * cm, title=TITRE)
    story = [Paragraph(TITRE, s_titre)]
    for p in INTRO:
        story.append(Paragraph(p, s_txt))
    story.append(Spacer(1, 6))
    story.append(Paragraph(TITRE_TABLEAU, s_h2))
    story.append(table(ETAT_FINAL, [4.5 * cm, 3.5 * cm, 9 * cm]))

    for num, (titre, texte, commandes, note) in enumerate(ETAPES, 1):
        bloc = [Paragraph(f"Étape {num} — {titre}", s_h2)]
        for p in texte:
            bloc.append(Paragraph(p, s_txt))
        if commandes:
            bloc.append(Preformatted(commandes.strip("\n"), s_code, maxLineLength=88,
                                     splitChars=" ", newLineChars="      "))
        if note:
            bloc.append(Paragraph(f"<i>{note}</i>", s_txt))
        story.append(KeepTogether(bloc[:3]))
        story.extend(bloc[3:])

    story.append(Paragraph(TITRE_FIN, s_h2))
    for p in RESTE_A_FAIRE:
        story.append(Paragraph("• " + p, s_txt))

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"PDF genere : {out}")


if __name__ == "__main__":
    main()
