"""Deterministic two-page German Writer companion, actual guest screenshot."""
import argparse,html,re
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Preformatted,PageBreak,Image
ROOT=Path(__file__).resolve().parents[1]
def build(source,screenshot,output):
    for name,file in (("Serif","DejaVuSerif.ttf"),("SerifBold","DejaVuSerif-Bold.ttf"),("Sans","DejaVuSans.ttf"),("SansBold","DejaVuSans-Bold.ttf"),("Mono","DejaVuSansMono.ttf")):
        pdfmetrics.registerFont(TTFont(name,"/usr/share/fonts/truetype/dejavu/"+file))
    pdfmetrics.registerFontFamily("Serif",normal="Serif",bold="SerifBold",italic="Serif",boldItalic="SerifBold")
    ink=colors.HexColor("#142637");teal=colors.HexColor("#126579")
    styles={"title":ParagraphStyle("Title",fontName="SansBold",fontSize=30,leading=35,textColor=ink,spaceAfter=5*mm),
            "h":ParagraphStyle("H",fontName="SansBold",fontSize=18,leading=22,textColor=teal,spaceAfter=3*mm,keepWithNext=True),
            "p":ParagraphStyle("P",fontName="Serif",fontSize=10.4,leading=15.1,textColor=ink,spaceAfter=3*mm),
            "caption":ParagraphStyle("Caption",fontName="Sans",fontSize=8,leading=10,textColor=ink,spaceAfter=3*mm),
            "code":ParagraphStyle("Code",fontName="Mono",fontSize=8.5,leading=11,textColor=ink,backColor=colors.HexColor("#eff4f6"),borderPadding=5,spaceAfter=3*mm)}
    story=[];paragraph=[];code=[];coding=False
    def markup(s):return re.sub(r"\*\*(.+?)\*\*",r"<b>\1</b>",html.escape(s))
    def flush():
        if paragraph:story.append(Paragraph(markup(" ".join(paragraph)),styles["p"]));paragraph.clear()
    for line in Path(source).read_text().splitlines():
        if line.startswith("```"):
            if coding:story.append(Preformatted("\n".join(code),styles["code"]));code.clear()
            else:flush()
            coding=not coding;continue
        if coding:code.append(line);continue
        if line=="<!-- PAGE -->":flush();story.append(PageBreak())
        elif line=="<!-- SCREENSHOT -->":
            flush();story.append(Image(str(screenshot),width=171*mm,height=171*480/854*mm))
            story.append(Paragraph("Tatsächlicher Gast-Framebuffer (854 × 480), funktionales Modell, kein Hardwarefoto.",styles["caption"]))
        elif line.startswith("# "):flush();story.append(Paragraph(markup(line[2:]),styles["title"]))
        elif line.startswith("## "):flush();story.append(Paragraph(markup(line[3:]),styles["h"]))
        elif not line.strip():flush()
        else:paragraph.append(line)
    flush();assert not coding
    def header(canvas,doc):
        w,h=A4;canvas.setStrokeColor(teal);canvas.setLineWidth(1)
        canvas.line(18*mm,h-15*mm,w-18*mm,h-15*mm)
        canvas.setFont("SansBold",8);canvas.setFillColor(teal);canvas.drawString(18*mm,h-12*mm,"ATLAS 16  ·  SYSTEMBUCH / TECHNISCHER NACHTRAG")
        canvas.setFont("Sans",8);canvas.setFillColor(ink);canvas.drawString(18*mm,12*mm,"AtlasWriter 0.1  |  SDK 0.11  |  Entwicklungsedition")
        canvas.drawRightString(w-18*mm,12*mm,str(doc.page))
    doc=SimpleDocTemplate(str(output),pagesize=A4,leftMargin=18*mm,rightMargin=18*mm,topMargin=24*mm,bottomMargin=20*mm,
        title="AtlasWriter - Kurzanleitung",author="Atlas16-Projekt")
    def stable(*a,**kw):kw["invariant"]=1;return Canvas(*a,**kw)
    doc.build(story,onFirstPage=header,onLaterPages=header,canvasmaker=stable)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("screenshot",type=Path);p.add_argument("output",type=Path);p.add_argument("--source",type=Path,default=ROOT/"Doc/AtlasWriter-Handbuch-SDK11.md");a=p.parse_args()
    build(a.source,a.screenshot,a.output)
