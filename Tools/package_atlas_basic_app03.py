"""Deterministic offline Atlas BASIC app SDK 0.3, isolated native ROM only."""
import argparse,hashlib,sys,tempfile,zipfile
from pathlib import Path
from build_atlas_app_runner import build as runner
from build_atlas_programming_editor import build as editor
ROOT=Path(__file__).resolve().parents[1]
def package(output,book):
    sdk=ROOT/"Software/sdk";apps=ROOT/"Software/apps"
    data={}
    for n in ("atlas_basic.py","atlas_basic_app.py","atlas_os_api.py"):
        data["sdk/"+n]=(sdk/n).read_bytes()
    for n in ("COUNTER","BUFFER","ARITH"):
        data["examples/"+n+".BAS"]=(sdk/(n+".BAS")).read_bytes()
    data["atlas_edit_languages.json"]=(apps/"atlas_edit_languages.json").read_bytes()
    data["Handbuch/Atlas16-Lehrbuch.pdf"]=Path(book).read_bytes()
    for n in ("atlas_basic_app_03.md","atlas_edit_programming_preview.md","atlas_atx3_native_isolated.md","atlas_os_app_abi_draft.md"):
        data["Handbuch/"+n]=(ROOT/"Spec"/n).read_bytes()
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);runner(p/"AtlasApp-Runtime.html",examples_dir=p/"programs");editor(p/"AtlasEdit-Programming-Preview.html")
        for n in ("AtlasApp-Runtime.html","AtlasEdit-Programming-Preview.html"):data[n]=(p/n).read_bytes()
        for f in (p/"programs").glob("*.ATX3"):data["programs/"+f.name]=f.read_bytes()
    data["START-HIER.txt"]=("""ATLAS16 — Atlas BASIC App SDK 0.3 (isolierter nativer ROM-Test)

1. ZIP in ein neues Verzeichnis entpacken; keine alte SDK-Installation überschreiben.
2. AtlasApp-Runtime.html lokal im Browser öffnen.
   COUNTER startet eingebaut: + / - drücken, in GUI wechseln, Buttons testen.
   BUFFER und ARITH über Beispiel-Auswahl starten.
3. AtlasEdit-Programming-Preview.html öffnen, eine Quelldatei laden oder
   einen Namen mit Endung .BAS wählen. Die Datei atlas_edit_languages.json
   enthält die editierbaren Regeln für Syntaxfarben und Einrückung.
   Der Editor ist auf 1024 ASCII-Zeichen begrenzt; Enter, Tab/Shift+Tab
   und alle vier Pfeiltasten sind verfügbar, TEXT/GUI teilen den Text.
4. Eine eigene .BAS-Datei über Quelltext exportieren auf den PC speichern.
   Im entpackten Hauptordner im Terminal kompilieren, beispielsweise:
      python3 sdk/atlas_basic.py --app examples/COUNTER.BAS MEINPROG.ATX3
   Windows: py -3 sdk/atlas_basic.py --app examples/COUNTER.BAS MEINPROG.ATX3
   Python 3.10+ genügt, keine externen Pakete. Ausgabe darf noch nicht existieren.
   Dann in AtlasApp-Runtime.html "Eigene ATX3-Datei" wählen.
5. Die Sprachreferenz befindet sich im Handbuch Kapitel 17.10 und in
   Handbuch/atlas_basic_app_03.md. Die vollständige Testcheckliste für
   diese SDK-Version liegt in TESTCHECKLISTE.md.

Status: tatsächlicher ATX3-Loader, Event-Interpreter und Editorbytecode
laufen als Hack+-Maschinencode in einem CPU-Emulator. Die gemeinsame
Bilddarstellung und Programmierassistenz laufen im Browser (Host).
Dies ist KEIN direkt auf das FPGA zu ladender Gesamt-ROM-Build. Dateiladen
und Export sind PC-Funktionen; AtlasFS-Schreiben und On-Target-Compiler
sind noch offen. Keine vollständige GFA BASIC-Kompatibilität behauptet.
""").encode("utf-8")
    data["TESTCHECKLISTE.md"]=("""# Atlas BASIC App SDK 0.3 — Testblatt

Datum/PC/Browser: ____________________  | Paket-SHA256: ____________________

Diese Checkliste ist **nur PC/Runtime**. Nicht auf den DE10-Nano flashen.
Die physische FPGA-Gesamtabnahme wird separat durchgeführt.

| Nr. | Test | Soll | Ist / Fehler-ID |
|---|---|---|---|
| A1 | ZIP in neues Verzeichnis entpacken; SHA256SUMS prüfen | keine beschädigte Datei | |
| A2 | AtlasApp-Runtime.html offline öffnen | COUNTER, TEXT, Zahl 0 | |
| A3 | zweimal +, einmal - | Zahl 1 | |
| A4 | GUI, + Button, - Button, zurück TEXT | derselbe Zählerstand 1 | |
| A5 | BUFFER, Buchstabe Z, Wechsel GUI/Text | AZCD in beiden Modi | |
| A6 | ARITH laden | -32768, 65535, 5, -5, 1, 10; GUI gesperrt | |
| A7 | programmes/COUNTER.ATX3 über Dateiauswahl laden | Counter wieder 0 | |
| E1 | AtlasEdit-Programming-Preview.html, examples/COUNTER.BAS öffnen | Dateiname, BASIC-Regeln, farbige Schlüsselwörter | |
| E2 | Neue Instanz, APP TEXT, Enter; DRAW TEXT, Enter | neue Zeile 2 Leerzeichen | |
| E3 | LABEL 0,0,"Hallo", Enter; ENDDRAW, Enter | ENDDRAW automatisch ausgerückt | |
| E4 | Alle vier Pfeile, Backspace/Delete; GUI/TEXT wechseln | derselbe Text und Cursor | |
| E5 | Dateiname MEINPROG.BAS; als Quelltext exportieren | PC-Datei MEINPROG.BAS | |
| E6 | Setup exportieren, Farbwert #RRGGBB ändern und zurück laden | Farben ändern, Dokument bleibt | |
| E7 | Dateiname z.B. TEST.PY / TEST.C / TEST.JACK / TEST.ASM | jeweilige Spracherkennung | |
| K1 | Quelltext als MEINPROG.BAS im Paketordner speichern, Terminalbefehl unten | neue MEINPROG.ATX3-Datei | |
| K2 | MEINPROG.ATX3 im AtlasApp-Runtime öffnen | Ausgabe Hallo, nur TEXT | |
| K3 | Compilerbefehl erneut ausführen | Fehler, alte ATX3 unverändert | |
| K4 | ungültige BASIC-Syntax übersetzen | genaue Fehlermeldung, kein Programm | |

K1 (Linux/Mint): `python3 sdk/atlas_basic.py --app MEINPROG.BAS MEINPROG.ATX3`

Windows: `py -3 sdk/atlas_basic.py --app MEINPROG.BAS MEINPROG.ATX3`

Ein vollständiger minimaler eigener Quelltext:

```basic
APP TEXT
DRAW TEXT
  LABEL 0, 0, "Hallo"
ENDDRAW
```

## Fehlerprotokoll

- Paketversion, Testnummer, Betriebssystem/Browser:
- Erwartet / tatsächlich gesehen:
- Genaue Eingabe bzw. Kommando:
- Vollständige Fehlermeldung oder Screenshot:
- Wiederholbar? Änderungswunsch:

Erst testen, wenn es zeitlich passt. Die Liste ist unabhängig von der
echten Hardwareabnahme; fehlende FPGA-Tests hier nicht als Fehler werten.
""").encode("utf-8")
    # Correct path in checklist and never package stale/mixed root files.
    data["TESTCHECKLISTE.md"]=data["TESTCHECKLISTE.md"].replace(b"programmes/",b"programs/")
    data["SHA256SUMS.txt"]="".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n,b in sorted(data.items())).encode()
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,"x",zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(data.items()):
            zi=zipfile.ZipInfo("Atlas-BASIC-App-SDK-0.3/"+n,date_time=(1980,1,1,0,0,0))
            zi.compress_type=zipfile.ZIP_DEFLATED;zi.external_attr=0o100644<<16
            z.writestr(zi,b)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None and len(z.namelist())==len(data)
        for n,b in data.items():assert z.read("Atlas-BASIC-App-SDK-0.3/"+n)==b
    return hashlib.sha256(output.read_bytes()).hexdigest(),len(data)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--book",type=Path,default=ROOT/"Doc/Atlas16-Lehrbuch.pdf");a=p.parse_args()
    sha,n=package(a.output,a.book);print(f"PASS SDK 0.3 {n} entries SHA256 {sha}")
