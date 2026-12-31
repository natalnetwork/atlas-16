"""Deterministic PC-only AES1c test package, with optional absent-app fixture."""
import argparse,hashlib,zipfile
from pathlib import Path
from package_atlas_desktop_scene_candidate import ALERT_HTML
DISK_PIN='3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51'
MISSING_PIN='390a42398c2c6270376524526d19ec264206f94c7db65001f51ca70ad71d4a2f'
README='''Atlas16 – Desktop-Fehlerdialog – AES1c
======================================
PC-/Browser-Prüfstand, kein FPGA-Bitstream, kein neues SDK-Release.
Die bestehende SDK-Version und die echten Datenträger bleiben unverändert.

1. ZIP getrennt entpacken; Atlas16-Desktop-AES1c.html im Browser öffnen.
   Run anklicken, DESKTOP in der Kommandozeile eingeben und Send drücken.
2. Terminal-Symbol oder Terminal-Menü anklicken. Die native AtlasOS-MessageBox
   „Terminal / Not available yet.“ bleibt im Grafikmodus. Mit OK, Enter oder
   Escape schließen; der ursprüngliche Desktop kehrt pixelgenau zurück.
3. Calc, Editor oder Writer anklicken: vorhandene Anwendungen starten weiter.
   Escape führt zum Desktop zurück. Files und der normale Desktop-Escape
   behalten ihre bisherigen TEXT-Funktionen. RUNGUI COUNTER.ATX und F2 sind
   weiterhin verfügbar.
4. Optional: über die Abbild-Auswahl missing-apps.img aus diesem Paket öffnen,
   Run klicken, DESKTOP eingeben. Editor, Writer und Calc fehlen absichtlich
   in diesem gültigen TEST-Abbild. Jeder Klick muss eine eigene Meldung
   „Application not found.“ anzeigen, ohne zum Textmodus zu wechseln.
   Die eingebaute APPS32.IMG lässt sich per Demo-Abbild wieder anwählen.

Korrupte oder unlesbare Daten werden nicht als „nicht installiert“ behauptet.
Die Prüfung findet vor dem Übergang zum Textmodus statt; die bereits geprüften
Dateidaten werden für einen vorhandenen Programmstart erneut genutzt, nicht
nochmals gelesen. Vollständige Widgets und physische FPGA-Abnahme sind offen.
'''
def sha(x):return hashlib.sha256(x).hexdigest()
def create(candidate,missing,screenshot,out):
    html=(candidate/'candidate.html').read_bytes();disk=(candidate/'APPS32.IMG').read_bytes();missing=missing.read_bytes();assert sha(html)==ALERT_HTML and sha(disk)==DISK_PIN and sha(missing)==MISSING_PIN
    image=screenshot.read_bytes();assert image.startswith(b'\x89PNG\r\n\x1a\n')
    files={'START-HIER.txt':README.encode(),'Atlas16-Desktop-AES1c.html':html,'APPS32.IMG':disk,'missing-apps.img':missing,'Screenshot-Terminal.png':image}
    files['SHA256SUMS']=''.join(f'{sha(data)}  {name}\n' for name,data in sorted(files.items())).encode()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in files.items():
            info=zipfile.ZipInfo(name,date_time=(2026,12,30,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,data)
    with zipfile.ZipFile(out) as z:assert z.testzip() is None and set(z.namelist())==set(files) and all(z.read(n)==d for n,d in files.items())
    print('PASS 6-member exact PC preview',sha(out.read_bytes()),out.stat().st_size)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('missing',type=Path);p.add_argument('screenshot',type=Path);p.add_argument('out',type=Path);a=p.parse_args();create(a.candidate,a.missing,a.screenshot,a.out)
