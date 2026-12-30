"""Deterministic, deliberately PC-only AES1b test handoff."""
import argparse,hashlib,zipfile
from pathlib import Path
from package_atlas_modal_alert_candidate import HTML_PIN
DISK_PIN='3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51'
README='''Atlas16 – Desktop-Help – AES1b
================================
AUSDRÜCKLICH PC-/Browser-Prüfstand, kein FPGA-Bitstream, kein neues SDK-Release.
Dieser Entwicklungsstand verändert oder ersetzt kein bestehendes SDK.
Die enthaltenen Beispiele und APPS32.IMG sind nur lesbar; kein Zugriff auf eine echte SD-Karte.

1. ZIP in einen eigenen Ordner entpacken. Atlas16-Desktop-Help-AES1b.html
   im Browser öffnen; Internet wird nicht benötigt. Run anklicken und auf ATLAS> warten.
   Das eingebaute APPS32-Abbild und ATLAS.FNT werden normalerweise automatisch geladen.
   Wenn nicht: MOUNT und FONT ATLAS.FNT über die Kommandozeile ausführen.
2. RUNGUI COUNTER.ATX eingeben und Send/Enter drücken. Der Counter erscheint im Grafikmodus.
3. Auf den Bildschirm klicken (Tastaturfokus), F2 drücken. AtlasOS-Hilfe erscheint.
   Erst jetzt Enter oder Escape drücken, oder mit der Maus OK wählen.
   Der Counter muss in genau derselben Anzeige und mit unverändertem Wert zurückkehren.
4. F2 erneut drücken, Maus auf OK bewegen, drücken und loslassen. Die alte Ansicht muss
   vollständig zurückkehren. Ein Drag aus der Schaltfläche soll nicht bestätigen.
5. Plus und Minus im Counter anklicken, F1 zum Textmodus und erneut F1 zum Grafikmodus,
   dann Escape zum Beenden. Alle bisherigen Funktionen bleiben im Prüfbild verfügbar.
6. In AtlasEdit/Writer und Textmodus bleibt F2 in dieser ersten Integration noch unverändert.
   Das ist eine bewusste Grenze; allgemeine App-API, Overlays, Fensterverwaltung und
   physische DE10-Nano-Abnahme sind noch offen.

Falls etwas abweicht: Schritt, beobachtete Anzeige und ggf. Fehlertext notieren.
Keine Quartus-Programmierung oder Hardwareänderung mit diesem ZIP.
Der Screenshot stammt aus dem echten Chromium-Prüflauf, nicht aus einem Mockup.
'''
def sha(data):return hashlib.sha256(data).hexdigest()
def create(candidate,screenshot,out):
    html=(candidate/'candidate.html').read_bytes();disk=(candidate/'APPS32.IMG').read_bytes()
    assert sha(html)==HTML_PIN and sha(disk)==DISK_PIN
    image=screenshot.read_bytes();assert image.startswith(b'\x89PNG\r\n\x1a\n')
    files={'START-HIER.txt':README.encode(),'Atlas16-Desktop-Help-AES1b.html':html,'APPS32.IMG':disk,'Screenshot-AES1b.png':image}
    files['SHA256SUMS']=(''.join(f'{sha(data)}  {name}\n' for name,data in sorted(files.items()))).encode()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in files.items():
            info=zipfile.ZipInfo(name,date_time=(2026,12,30,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,data)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None and set(z.namelist())==set(files)
        for name,data in files.items():assert z.read(name)==data
    print('PASS 5-member test-only ZIP exact',sha(out.read_bytes()),out.stat().st_size)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('screenshot',type=Path);p.add_argument('out',type=Path);a=p.parse_args();create(a.candidate,a.screenshot,a.out)
