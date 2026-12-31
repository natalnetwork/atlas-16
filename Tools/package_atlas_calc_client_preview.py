"""Deterministic AES2d real native Calc app preview, no hardware file."""
import argparse,hashlib,zipfile
from pathlib import Path
from package_atlas_calc_client_candidate import ROM_PIN,HTML_PIN
from package_atlas_desktop_missing_preview import DISK_PIN

README='''Atlas16 – AES2d Calc-Fenster (PC-Test, kein RC1)
================================================
Dieses Paket enthält den echten AtlasOS-Gastcode im Offline-Emulator.
Es enthält KEIN FPGA-Bitstream und keine Freigabe für echte Datenträger.

1. Separat entpacken; Atlas16-Calc-Window.html im Browser öffnen.
2. Run klicken, DESKTOP eingeben und Send/Enter auslösen.
3. Im Desktop Calc anklicken. Die echte Calc-App erscheint im ersten
   festen nativen Anwendungsfenster. + und - verändern das Ergebnis.
4. Zum Schließen das X oben rechts anklicken: der Desktop erscheint ohne
   Wechsel zum Textmodus. Anpacken und außerhalb des X loslassen darf
   nicht schließen. F1 ist weiterhin der ausdrückliche Frontendwechsel;
   F2 zeigt native Hilfe, Enter schließt die Hilfe und stellt Calc wieder her.
5. Editor/Writer und die übrigen Desktop-Aktionen verhalten sich wie im
   bisherigen Stand. Text mode ist weiter der bewusste Menüpunkt zur CLI.

Noch nicht enthalten: dynamische Window-Objekttabelle im vorhandenen
Calc-/Editor-/Writer-Apppfad, Ziehen/Größenänderung/Maximieren in diesen
Apps, Desktop-Compositing hinter dem aktiven Fenster, echte FPGA-Abnahme.
Die separate AES2b-Fensterdemo ist dafür ein eigener geprüfter Prüfstand.
Die enthaltene APPS32.IMG ist das unveränderte Demo-Dateisystem.
'''
def sha(x):return hashlib.sha256(x).hexdigest()
def create(candidate,screenshot,out):
    html=(candidate/'candidate.html').read_bytes();disk=(candidate/'APPS32.IMG').read_bytes()
    assert sha(html)==HTML_PIN and sha(disk)==DISK_PIN
    assert sha((candidate/'instruction_store.rom16le').read_bytes())==ROM_PIN
    image=screenshot.read_bytes();assert image.startswith(b'\x89PNG\r\n\x1a\n')
    files={'START-HIER.txt':README.encode(),'Atlas16-Calc-Window.html':html,'APPS32.IMG':disk,'Screenshot-Calc.png':image}
    files['SHA256SUMS']=''.join(f'{sha(data)}  {name}\n' for name,data in sorted(files.items())).encode()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in files.items():
            info=zipfile.ZipInfo(name,date_time=(2026,12,31,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,data)
    with zipfile.ZipFile(out) as z:assert z.testzip() is None and set(z.namelist())==set(files) and all(z.read(n)==d for n,d in files.items())
    print('PASS 5-member exact native Calc PC preview',sha(out.read_bytes()),out.stat().st_size)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('screenshot',type=Path);p.add_argument('out',type=Path);a=p.parse_args();create(a.candidate,a.screenshot,a.out)
