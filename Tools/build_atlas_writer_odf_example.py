"""Generate an original Writer interchange example; PC reference only."""
import argparse,io
from pathlib import Path
from PIL import Image,ImageDraw
from atlas_writer_odf import Style,Text,Picture,Paragraph,Document,picture_from_bytes,encode_awd,decode_awd,export_odt,import_odt
def artwork(kind):
    im=Image.new("RGB",(240,120),"#eef3f6");d=ImageDraw.Draw(im)
    if kind=="JPEG":
        # Original simple FPGA/host block illustration, no copied assets.
        d.rounded_rectangle((12,18,95,102),radius=8,fill="#183d58",outline="#10283c",width=2)
        d.rounded_rectangle((145,18,228,102),radius=8,fill="#2e6f73",outline="#164953",width=2)
        for y in (35,60,85):
            d.line((96,y,144,y),fill="#d09c4d",width=4)
            d.polygon([(139,y-5),(144,y),(139,y+5)],fill="#d09c4d")
        for x in range(25,84,12):
            for y in range(30,93,12):d.rectangle((x,y,x+5,y+5),fill="#e8eef2")
        d.rectangle((158,32,214,89),outline="#dbe9e9",width=3)
        for y in (46,60,74):d.line((166,y,205,y),fill="#dbe9e9",width=2)
    else:
        d.rectangle((15,18,225,102),fill="#ffffff",outline="#183d58",width=3)
        for i,col in enumerate(("#183d58","#2e6f73","#d09c4d","#c4544b")):
            d.rectangle((25+i*49,28,65+i*49,92),fill=col)
        d.line((25,90,214,29),fill="#ffffff",width=2)
    out=io.BytesIO();im.save(out,kind,quality=95 if kind=="JPEG" else None);return out.getvalue()
def example():
    body=Style("FreeSerif",24);sans=Style("FreeSans",24);strong=Style("FreeSans",24,True)
    mono=Style("FreeMono",22);note=Style("FreeSerif",22,False,True)
    def p(text,style=body,alignment="left",tabs=()):return Paragraph(alignment,tabs,(Text(style,text),))
    return Document((2000,2000,2200,2200),(
        p("AtlasWriter",Style("FreeSans",42,True),"center"),
        p("Dokumentenaustausch mit OpenDocument",Style("FreeSerif",28,False,True),"center"),
        Paragraph(),
        Paragraph("left",(),(Text(strong,"Ein 16-Bit-Computer, ein offenes Dateiformat."),Text(body," Dieses Beispiel demonstriert den geplanten Dokumentaufbau des Atlas16: unterschiedliche Schriften, Absätze, Tabulatoren und eingebettete Bilder."))),
        Paragraph(),
        p("Format und Funktion",Style("FreeSans",30,True)),
        p("Datei\tFormat\tVerwendung",Style("FreeMono",22,True),tabs=(3400,7100)),
        p("WORD.AWD\tnativ\tAtlasWriter-Modell",mono,tabs=(3400,7100)),
        p("WORD.ODT\tODF 1.2\tLinux und Windows",mono,tabs=(3400,7100)),
        Paragraph(),
        p("Zentrierter Absatz",Style("FreeSans",26,False,False,True),"center"),
        p("Dieser Absatz ist rechtsbündig.",note,"right"),
        p("Dieser Absatz verwendet Blocksatz. Das Ziel ist ein Dokument, das sich zwischen dem Atlas16 und einer Office-Anwendung austauschen lässt, ohne den ursprünglichen Inhalt stillschweigend zu verändern.",body,"justify"),
        Paragraph(),
        Paragraph("left",(),(picture_from_bytes(artwork("JPEG"),5200,2600,"Schematische HPS-FPGA Verbindung"),
            Text(sans,"    JPG-Bild: eingebettete Grafik"))),
        Paragraph("left",(),(picture_from_bytes(artwork("BMP"),5200,2600,"Farbflächen aus BMP-Quelle"),
            Text(sans,"    BMP-Quelle: verlustfrei als PNG"))),
        Paragraph(),
        p("Entwicklungsstand: PC-Referenz des Dateiformats. Die native AtlasWriter-Oberfläche und die physische Hardwareabnahme folgen separat.",note),
    ))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("destination",type=Path);a=p.parse_args()
    a.destination.mkdir(parents=True,exist_ok=True)
    d=example();awd=encode_awd(d);odt=export_odt(d);assert decode_awd(awd)==d and import_odt(odt)==d
    for name,data in (("AtlasWriter-Beispiel.awd",awd),("AtlasWriter-Beispiel.odt",odt)):
        with (a.destination/name).open("xb") as f:f.write(data)
    print("PASS original AtlasWriter example exact AWD1/ODT roundtrip")
if __name__=="__main__":main()
