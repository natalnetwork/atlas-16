"""Deterministic PC-only AES1d test package, with optional absent-app fixture."""
import argparse,hashlib,zipfile
from pathlib import Path
from package_atlas_desktop_direct_candidate import HTML_PIN
from package_atlas_desktop_missing_preview import DISK_PIN,MISSING_PIN
README='''Atlas16 – Desktop-Direktstart – AES1d
======================================
PC-/Browser-Prüfstand, kein FPGA-Bitstream, kein neues SDK-Release.
Die bestehende SDK-Version und die echten Datenträger bleiben unverändert.

1. ZIP getrennt entpacken; Atlas16-Desktop-AES1d.html im Browser öffnen.
   Run anklicken, DESKTOP in der Kommandozeile eingeben und Send drücken.
2. Editor, Writer und Calc per Schaltfläche anwählen; Editor-Symbol und
   Calc-Menü funktionieren ebenfalls. Kein Textmodus dazwischen. In der
   jeweiligen App mit Escape schließen: Desktop erscheint ohne Textmodus.
3. Files und Terminal (Menü und Symbol) sind noch Platzhalter. Sie zeigen
   eine native MessageBox, keine Rückkehr zur Kommandozeile. OK/Enter/Escape
   schließen nur die MessageBox.
4. Desktop-Escape führt nicht mehr zu TEXT. Das alte X ist entfernt.
   Einzig der sichtbare Menüpunkt Text mode öffnet die Kommandozeile.
   F1 in einer laufenden dualen App ist weiterhin der bewusst gewählte
   App-Frontend-Wechsel, kein Wechsel zur Kommandozeile.
5. Optional: missing-apps.img aus diesem Paket als Abbild wählen, Run und
   DESKTOP. Die drei fehlenden Apps melden ihren Namen ohne Moduswechsel.
   Das eingebaute APPS32-Abbild lässt sich per Demo-Abbild wieder anwählen.

Das Bild ist vom echten nativen Browserprüflauf. Der grafische Dateimanager,
Boot-Auswahl aus ATLAS.CONF, vollständige Menü-/Widgetbibliothek und physische
FPGA-Abnahme sind noch offen. Keine Quartus-Programmierung mit diesem ZIP.
'''
def sha(x):return hashlib.sha256(x).hexdigest()
def create(candidate,missing,screenshot,out):
    html=(candidate/'candidate.html').read_bytes();disk=(candidate/'APPS32.IMG').read_bytes();missing=missing.read_bytes();assert sha(html)==HTML_PIN and sha(disk)==DISK_PIN and sha(missing)==MISSING_PIN
    image=screenshot.read_bytes();assert image.startswith(b'\x89PNG\r\n\x1a\n')
    files={'START-HIER.txt':README.encode(),'Atlas16-Desktop-AES1d.html':html,'APPS32.IMG':disk,'missing-apps.img':missing,'Screenshot-Desktop.png':image}
    files['SHA256SUMS']=''.join(f'{sha(data)}  {name}\n' for name,data in sorted(files.items())).encode()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in files.items():
            info=zipfile.ZipInfo(name,date_time=(2026,12,30,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,data)
    with zipfile.ZipFile(out) as z:assert z.testzip() is None and set(z.namelist())==set(files) and all(z.read(n)==d for n,d in files.items())
    print('PASS 6-member exact PC preview',sha(out.read_bytes()),out.stat().st_size)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('missing',type=Path);p.add_argument('screenshot',type=Path);p.add_argument('out',type=Path);a=p.parse_args();create(a.candidate,a.missing,a.screenshot,a.out)
