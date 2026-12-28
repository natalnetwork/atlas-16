"""Consolidated unified native BASIC + GUI/TEXT offline SDK 0.5."""
import argparse,hashlib,zipfile,tempfile,sys
from pathlib import Path
from package_atlas_native_app04 import package as base_package
from build_atlas_app_disk import build
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/simulator"))
from build_desktop_preview import build as runtime
def package(output,font,license_file,book):
    data={}
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);base_package(p/"sdk04.zip",font,license_file,book)
        with zipfile.ZipFile(p/"sdk04.zip") as z:
            for n in z.namelist():
                key=n.split("/",1)[1]
                if key not in ("APPS04.IMG","Atlas16-Native-App-Runtime-0.10.html","SHA256SUMS.txt"):
                    data[key]=z.read(n)
        disk=build(font,True);(p/"APPS05.IMG").write_bytes(disk)
        runtime(font,p/"Atlas16-Native-App-Runtime-0.11.html",p/"APPS05.IMG",license_file,True,True)
        data["Atlas16-Native-App-Runtime-0.11.html"]=(p/"Atlas16-Native-App-Runtime-0.11.html").read_bytes()
        data["APPS05.IMG"]=disk
    for name in ("COUNT.BAS","BAD.BAS"):
        data["examples/"+name]=(ROOT/"Software/sdk"/name).read_bytes()
    data["Handbuch/atlas_basic_native_01.md"]=(ROOT/"Spec/atlas_basic_native_01.md").read_bytes()
    data["START-HIER.txt"]="""ATLAS16 — Native App SDK 0.5 / Runtime 0.11 (PC)

1. ZIP in ein neues Verzeichnis entpacken; Version 0.4 bleibt unverändert.
2. Atlas16-Native-App-Runtime-0.11.html lokal öffnen; Start drücken.
   APPS05.IMG ist eingebaut. Kein manuelles Einlegen erforderlich.
3. MOUNT, BASIC COUNT.BAS eingeben (nach jedem Befehl auf ATLAS> warten).
   Ausgabe 0, 1, 2, 30, 4 und BASIC OK 42. Das ist der echte
   native Quelltextinterpreter in der ROM, kein PC-Crosscompiler.
   BASIC BAD.BAS demonstriert BASIC ERROR 4 LINE 2 ohne Teil-Ausgabe.
4. FONT ATLAS.FNT, RUNGUI COUNTER.ATX. Maus +/−, F1 wechselt TEXT/GUI,
   Escape schließt die App. RUN EDIT.ATX startet AtlasEdit.
   Dieselbe ROM enthält Interpreter, Desktop und GUI-Widgets.
5. TESTCHECKLISTE.md enthält die kumulative Testliste und Fehlerprotokoll.

Eigenes natives BASIC-Programm:
  Neue Textdatei MEIN.BAS mit ASCII-Quelltext (z. B. PRINT 42).
  python3 sdk/atlasfs.py pack MEIN.IMG MEIN.BAS=MEIN.BAS
  Eigenes Abbild im Browser wählen, Start, MOUNT, BASIC MEIN.BAS.
  Windows: py -3 statt python3. Der PC packt nur die Datei, er
  übersetzt oder interpretiert die Sprache nicht.

Eigene TEXT/GUI/BOTH-App:
  In AtlasEdit-Programming-Preview.html oder einem Texteditor schreiben.
  Beispiele COUNTER.BAS, BUFFER.BAS und ARITH.BAS sind App-Quelltexte.
  python3 sdk/atlas_basic.py --app examples/COUNTER.BAS MEINPROG.ATX3
  python3 sdk/atlasfs.py pack APP.IMG MEINPROG.ATX=MEINPROG.ATX3 ATLAS.FNT=ATLAS.FNT
  APP.IMG laden, Start, MOUNT, FONT ATLAS.FNT, RUNGUI MEINPROG.ATX.
  APPS05 laden setzt das mitgelieferte Abbild wieder ein.

Der native numerische BASIC-Interpreter unterstützt A-Z, + - *,
signed Vergleiche, LET/PRINT/EXIT, IF/ELSE/ENDIF und WHILE/WEND.
Maximal 2048 ASCII-Zeichen, 256 Zeilen, 128 Zeichen/Zeile,
32 offene Blöcke, 2048 erreichte Zeilen und 64 numerische Ausgaben.
Kein GFA BASIC vollständig, noch keine Strings/FOR/APP-Anweisungen
im nativen Interpreter. Der bisherige App-Crosscompiler unterstützt
die dokumentierte App-Syntax für TEXT/GUI/BOTH weiterhin.
Handbuch Kapitel 17.12 erläutert den Interpreter mit Beispielen;
17.10 und 17.11 den Crosscompiler und die nativen Widgets.

Wichtig: Die Runtime führt die tatsächliche Gast-ROM aus; das PC-
Gerätemodell ist funktional, nicht eine DE10-Nano-Abnahme. Kein SOF/RBF,
nichts flashen. Audio/Netz/SD-Schreiben/FPGA-Timing noch nicht abgenommen.
Syntaxfarben und Einrückung sind weiterhin in der separaten
Programmiereditor-Vorschau konfigurierbar, noch nicht im Gasteditor.

Teste erst, wenn es zeitlich passt. Die Liste ist kumulativ.
""".encode()
    checklist=data["TESTCHECKLISTE.md"].decode().replace("SDK 0.4","SDK 0.5").replace("Runtime 0.10","Runtime 0.11").replace("Runtime-0.10","Runtime-0.11").replace("APPS04","APPS05")
    anchor="\n\nBei jeder Eingabe auf ATLAS>"
    assert anchor in checklist
    checklist=checklist.replace(anchor,"""
| A19 | MOUNT, BASIC COUNT.BAS | 0, 1, 2, 30, 4, BASIC OK 42; Textprompt zurück | |
| A20 | BASIC BAD.BAS | BASIC ERROR 4 LINE 2; keine vorherige Ausgabe 99 | |
| A21 | anschließend FONT ATLAS.FNT, RUNGUI COUNTER.ATX | GUI, F1, ESC funktionieren in derselben ROM | |

"""+anchor.lstrip("\n"),1)
    anchor="## D. Echte FPGA-Abnahme"
    assert anchor in checklist
    checklist=checklist.replace(anchor,"""## C2. Eigener nativer BASIC-Quelltext (kein Crosscompiler)

MEIN.BAS im PC-Editor oder der Programmiereditor-Vorschau schreiben:

```basic
A=0
WHILE A<3
  PRINT A*2
  A=A+1
WEND
EXIT 7
```

```bash
python3 sdk/atlasfs.py pack MEINNAT.IMG MEIN.BAS=MEIN.BAS
```

| Nr. | Aktion | Soll | Ist / Fehler-ID |
|---|---|---|---|
| N1 | MEINNAT.IMG wählen, Start, MOUNT, BASIC MEIN.BAS | 0, 2, 4; BASIC OK 7 | |
| N2 | Eigenen Quelltext mit PRINT Z verwenden | undefinierte Variable: BASIC ERROR 4 LINE … | |
| N3 | WHILE 1 / WEND als zwei Zeilen, ohne EXIT | BASIC ERROR 7; kein unendlicher Lauf | |

Native BASIC 0.2 ist ein begrenzter numerischer Quelltextinterpreter.
Die APP/ON/DRAW-Syntax benutzt nach wie vor den PC-Crosscompiler.
Der BASIC-Befehl erwartet TEXT-Modus; Datei-Schreiben im Gast und
Syntaxhilfe im Gasteditor noch offen.

"""+anchor,1)
    checklist=checklist.replace("31k-Wörter-ROM","neuen 32.079-Wörter-ROM")
    data["TESTCHECKLISTE.md"]=checklist.encode()
    data["SHA256SUMS.txt"]="".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n,b in sorted(data.items())).encode()
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,"x",zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(data.items()):
            zi=zipfile.ZipInfo("Atlas-Native-App-SDK-0.5/"+n,date_time=(1980,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;zi.external_attr=0o100644<<16
            z.writestr(zi,b)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None and len(z.namelist())==len(data)
        for n,b in data.items():assert z.read("Atlas-Native-App-SDK-0.5/"+n)==b
    return hashlib.sha256(output.read_bytes()).hexdigest(),len(data)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--font",required=True,type=Path);p.add_argument("--license",required=True,type=Path);p.add_argument("--book",required=True,type=Path);a=p.parse_args()
    sha,n=package(a.output,a.font,a.license,a.book);print(f"PASS SDK 0.5 {n} entries SHA256 {sha}")
