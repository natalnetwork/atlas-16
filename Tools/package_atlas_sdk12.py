"""Reproducible PC-only SDK 0.12 archive from pinned SDK 0.11 and banked candidate."""
import argparse, hashlib, zipfile
from pathlib import Path
from build_atlas_os_overlay_candidate import SDK_SHA
from atlasfs import parse_image

def sha(b):return hashlib.sha256(b).hexdigest()
def package(previous,candidate,output):
    assert sha(previous.read_bytes())==SDK_SHA
    files={}
    with zipfile.ZipFile(previous) as z:
        for i in z.infolist():
            name=i.filename.split("/",1)[1]
            if name in {"SHA256SUMS.txt","APPS11.IMG","Atlas16-Native-Editor-Runtime-0.17.html"}:continue
            files[name]=z.read(i)
    img=(candidate/"APPS12.IMG").read_bytes()
    resources={e.name:e.data for e in parse_image(img).entries}
    files["APPS12.IMG"]=img
    files["Atlas16-Desktop-Runtime-0.18.html"]=(candidate/"Overlay-Candidate.html").read_bytes()
    for name in ("ATLAS.FNT","MONO.FNT","SERIF.FNT"):
        files[name]=files["programs/"+name]=resources[name]
    files["programs/WRITER.ATX"]=resources["WRITER.ATX"]
    files["ATLAS.CONF"]=b"DEFAULT_PARTITION=APPS12.IMG\nAUTO_MOUNT=1\n"
    addendum="""ATLAS16 — Native App SDK 0.12 / Runtime 0.18
NUR OFFLINE-EMULATOR (Banked ROM); nicht auf DE10-Nano flashen.

1. ZIP neu entpacken und Atlas16-Desktop-Runtime-0.18.html öffnen.
2. Start: APPS12.IMG und ATLAS.FNT werden automatisch geladen.
3. DESKTOP: Editor, Writer, Calc anklicken. Escape kehrt vom
   Desktop-Start zum Desktop zurück. Terminal führt zur Textkonsole;
   Files zeigt dort das Inhaltsverzeichnis.
4. In der Konsole Pfeil hoch/runter: acht letzte Befehle, editierbar.
   Bildschirm anklicken für native Tastatureingabe.
5. Writer: WOPEN LETTER.TXT oder RUNGUI WRITER.ATX; F1 TEXT/GUI.
   In GUI die Schaltflächen Sans, Mono, Serif wählen.
   Standard: ATLAS.FNT (FreeSans). Auswahl bleibt im aktuellen Gast
   aktiv. WRITER.CONF ist noch nicht implementiert.
6. ATLAS.CONF ist eine lokale Emulator-Konfiguration. Standard ist
   eingebettet; für Änderungen Datei speichern und über ATLAS.CONF
   auswählen. AUTO_MOUNT=0 deaktiviert das automatische Mounten;
   MOUNT und FONT ATLAS.FNT bleiben möglich. Für ein anderes Image
   dieses über den Image-Dateidialog auswählen (kein automatischer
   Zugriff auf Host-Dateisystem oder physische Partitionen).
7. Eigenes BASIC: NEW WELT.BAS, dann in den Bildschirm schreiben:
      PRINT "Hello World"
      EXIT 0
   Dateiname WELT.BAS, "Abbild-Kopie herunterladen", Escape.
   Neue IMG im Dateidialog auswählen, Start, bei Bedarf MOUNT,
   BASIC WELT.BAS. OPEN WELT.BAS lädt den Quelltext wieder.
   Noch kein direktes Schreiben in die Original-IMG.
8. Vorhandene Datei: OPEN COUNT.BAS (Editor), WOPEN LETTER.TXT
   (Writer), DIR für Dateinamen.

Das frühere Handbuch erklärt die Grundlagen; siehe den aktuellen
Nachtrag WAS-IST-NEU-0.12.md. Die physische FPGA-Integration des
neuen ROM-Bankings und das Mounten realer SD-Partitionen sind offen.

--- Historische Anleitung SDK 0.11, für bestehende Beispiele ---
"""
    files["START-HIER.txt"]=(addendum+files["START-HIER.txt"].decode().replace("APPS11","APPS12").replace("Atlas16-Native-Editor-Runtime-0.17.html","Atlas16-Desktop-Runtime-0.18.html")).encode()
    notes="""# SDK 0.12 – Desktop und Bedienung (Emulator)
- Native 8-Befehls-Historie, ↑/↓, Eingabeentwurf bleibt erhalten.
- Native App-Links und Escape-Rückkehr im Desktop.
- Automount über explizite Emulator-Bootkonfiguration ATLAS.CONF;
  Standard-IMG und AFN1-Schrift, keine Host-Pfade.
- AtlasWriter-Schriften Sans (ATLAS.FNT), Mono, Serif im Menü.
  Die schriftbezogenen Texte und Cursor bleiben beim Wechsel erhalten.
- Native Blitter-Optimierung: gleiche aufeinanderfolgende
  Glyphenzeilen werden als ein Rechteck gezeichnet.
- Host-Raster legt jeden logischen Scanline nur einmal aus.
  Keine physische FPGA-Leistungszusage; Modell-/Browser-Messwerte.
- Die ROM-Bankumschaltung ist ausschließlich ein PC-Funktionsmodell.
  Die bisherigen Hardware-Builds bleiben unverändert.

## Abnahme
1. Start -> DIR, ohne vorher MOUNT; VERSION, HELP, ↑/↓.
2. DESKTOP -> Editor, Writer, Calc; Esc jeweils zurück.
3. Writer: Buchstaben eingeben, Mono/Serif/Sans anklicken.
   Text/Cursor müssen erhalten bleiben; A4-PDF herunterladen.
4. ATLAS.CONF mit AUTO_MOUNT=0 wählen, Start, manuell MOUNT.
5. NEW WELT.BAS / PRINT "Hello World" / EXIT 0, Abbild-Kopie
   speichern, laden und BASIC WELT.BAS; OPEN WELT.BAS zum Editieren.
6. Original-IMG unverändert. Kein Flashen / kein echtes SD-Schreiben.

## Noch ausstehend
WRITER.CONF (Tabulatoren und Default-Font), echte persistente
AtlasFS-Schreibzugriffe, qualifiziertes banked ROM auf FPGA,
Boot-Handoff zur ausgewählten physischen Partition.
"""
    files["WAS-IST-NEU-0.12.md"]=notes.encode()
    files["TESTCHECKLISTE.md"]=files["WAS-IST-NEU-0.12.md"]+b"\n---\n\n"+files["TESTCHECKLISTE.md"]
    files["FONT-HERKUNFT.txt"]+=b"\nSDK 0.12: FreeMono.ttf und FreeSerif.ttf aus demselben GNU-FreeFont Debian-Paket, 14 Pixel, gleiche Lizenz. AFN1 SHA256:\n"+b"\n".join(f"{n} {sha(resources[n])}".encode() for n in ("MONO.FNT","SERIF.FNT"))+b"\n"
    for name in ("desktop.png","writer.png","writer.pdf"):
        if (candidate/name).is_file():files["Handbuch/SDK12-"+name]=(candidate/name).read_bytes()
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo("Atlas-Native-App-SDK-0.12/"+k)
            i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        for k,v in files.items():assert z.read("Atlas-Native-App-SDK-0.12/"+k)==v
    print(f"PASS SDK0.12 archive {len(files)} members, SHA256 {sha(output.read_bytes())}")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("previous",type=Path);p.add_argument("candidate",type=Path);p.add_argument("output",type=Path);a=p.parse_args();package(a.previous,a.candidate,a.output)
