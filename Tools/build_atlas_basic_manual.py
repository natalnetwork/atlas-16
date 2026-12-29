"""Reproducible small German BASIC PDF companion, independent of browser."""
import argparse,html,re
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Preformatted,PageBreak
ROOT=Path(__file__).resolve().parents[1]
def build(source,output):
    for name,file in (("Serif","DejaVuSerif.ttf"),("SerifBold","DejaVuSerif-Bold.ttf"),("Sans","DejaVuSans.ttf"),("SansBold","DejaVuSans-Bold.ttf"),("Mono","DejaVuSansMono.ttf")):
        pdfmetrics.registerFont(TTFont(name,"/usr/share/fonts/truetype/dejavu/"+file))
    pdfmetrics.registerFontFamily("Serif",normal="Serif",bold="SerifBold",italic="Serif",boldItalic="SerifBold")
    ink=colors.HexColor("#142637");teal=colors.HexColor("#126579")
    styles={
        "title":ParagraphStyle("Title",fontName="SansBold",fontSize=34,leading=40,textColor=ink,spaceAfter=12*mm),
        "h":ParagraphStyle("H",fontName="SansBold",fontSize=19,leading=24,textColor=teal,spaceAfter=5*mm,keepWithNext=True),
        "p":ParagraphStyle("P",fontName="Serif",fontSize=10.4,leading=15.4,textColor=ink,spaceAfter=3.5*mm),
        "code":ParagraphStyle("Code",fontName="Mono",fontSize=9.0,leading=12.4,textColor=ink,backColor=colors.HexColor("#eff4f6"),borderPadding=5,spaceBefore=1*mm,spaceAfter=4*mm),
    }
    def markup(s):
        return re.sub(r"\*\*(.+?)\*\*",r"<b>\1</b>",html.escape(s))
    story=[];paragraph=[];code=[];coding=False
    def flush():
        if paragraph:
            story.append(Paragraph(markup(" ".join(paragraph)),styles["p"]));paragraph.clear()
    text=Path(source).read_text()
    version=next((v for v in ("0.32","0.31","0.30","0.29","0.28","0.27","0.26","0.25","0.24","0.23","0.22","0.21","0.20","0.19","0.18","0.17","0.16","0.15","0.14","0.13","0.12","0.11","0.10","0.9","0.8") if f"Entwicklungsedition zum SDK {v}" in text),"0.7")
    for line in text.splitlines():
        if line.startswith("```"):
            if coding:
                story.append(Preformatted("\n".join(code),styles["code"]));code.clear()
            else:flush()
            coding=not coding;continue
        if coding:code.append(line);continue
        if line=="<!-- PAGE -->":flush();story.append(PageBreak())
        elif line.startswith("# "):flush();story.append(Paragraph(markup(line[2:]),styles["title"]))
        elif line.startswith("## "):flush();story.append(Paragraph(markup(line[3:]),styles["h"]))
        elif not line.strip():flush()
        else:paragraph.append(line)
    flush();assert not coding
    def page(canvas,doc):
        w,h=A4;canvas.setStrokeColor(teal);canvas.setLineWidth(1)
        canvas.line(18*mm,h-15*mm,w-18*mm,h-15*mm)
        canvas.setFont("SansBold",8);canvas.setFillColor(teal);canvas.drawString(18*mm,h-12*mm,"ATLAS 16  ·  SYSTEMBUCH / TECHNISCHER NACHTRAG")
        canvas.setFont("Sans",8);canvas.setFillColor(ink);canvas.drawString(18*mm,12*mm,f"Atlas BASIC {'0.11' if version=='0.32' else '0.10' if version=='0.31' else '0.9' if version=='0.30' else '0.8' if version=='0.29' else '0.7' if version=='0.28' else '0.6' if version=='0.27' else '0.5' if version in ('0.25','0.26') else '0.4'}  |  SDK {version}  |  Entwicklungsedition")
        canvas.drawRightString(w-18*mm,12*mm,str(doc.page))
    doc=SimpleDocTemplate(str(output),pagesize=A4,leftMargin=18*mm,rightMargin=18*mm,topMargin=24*mm,bottomMargin=20*mm,
        title="Atlas BASIC - Programmierhandbuch",author="Atlas16-Projekt")
    def stable_canvas(*a,**kw):
        kw["invariant"]=1
        return Canvas(*a,**kw)
    doc.build(story,onFirstPage=page,onLaterPages=page,canvasmaker=stable_canvas)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--source",type=Path,default=ROOT/"Doc/AtlasBASIC-Programmierhandbuch.md");a=p.parse_args()
    build(a.source,a.output)
