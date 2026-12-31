"""Deterministic BOOTMODE1 PC-only preview, native and adapter config examples."""
import argparse,hashlib,zipfile
from pathlib import Path
from package_atlas_boot_mode_candidate import HTML_PIN
from package_atlas_desktop_missing_preview import DISK_PIN
README='''Atlas16 – Startmodus – BOOTMODE1
================================
AUSDRÜCKLICH PC-/Browser-Prüfstand, kein FPGA-Bitstream oder neues SDK.
Die bestehende SDK-Version und echte Datenträger bleiben unverändert.

1. ZIP getrennt entpacken; Atlas16-BootMode.html im Browser öffnen.
   Run startet standardmäßig die Textkonsole (wie zuvor).
2. In der Textkonsole die Datei ATLAS.CONF aus diesem Paket über die
   ATLAS.CONF-Auswahl laden. Der Emulator startet neu; Run klicken.
   AtlasOS startet direkt im Desktop, ohne dass DESKTOP getippt wird.
   Ändere BOOT_MODE=DESKTOP in BOOT_MODE=TEXT und lade die Datei erneut,
   um die Textkonsole als Startmodus zu verwenden. Den Desktop verlässt
   man ausschließlich über den Menüpunkt Text mode.
3. Native Dateisystemprüfung: In der Textkonsole oder nach Reset das
   Abbild desktop.img wählen und Run klicken. Dieses gültige AtlasFS-Abbild
   enthält eine echte ATLAS.CONF mit BOOT_MODE=DESKTOP. text.img enthält
   BOOT_MODE=TEXT. Der native ROM-Code liest die Datei und hat Vorrang vor
   der externen Boot-Vorgabe. invalid.img dient zum Test der sicheren
   TEXT-Rückkehr mit verständlicher Fehlermeldung. Das eingebaute
   APPS32-Abbild kann mit dem Demo-Knopf wieder gewählt werden.
4. Native ATLAS.CONF: genau eine ASCII-Zeile BOOT_MODE=TEXT oder
   BOOT_MODE=DESKTOP (optional LF bzw. CRLF). Der externe PC-Bootadapter
   kann zusätzlich DEFAULT_PARTITION=APPS32.IMG und AUTO_MOUNT=0/1 lesen.
   Ist das native Abbild nicht gemountet, kann die native Datei nicht
   gelesen werden; die explizite externe Startvorgabe gilt. Ein nicht
   lesbares Abbild bei Automount oder ungültiger nativer Konfigurationsinhalt
   führt sicher zur Textkonsole.

Der gesicherte Startpfad ist nur ein PC-Test; der anfängliche Hardwarereset
hat weiterhin seine eigene Boot-/Anzeigesemantik. Config wird gelesen,
nicht automatisch auf echte SD geschrieben. Das spätere grafische
Systemeinstellungsfenster wird bewusst erst gegen Projektende entwickelt.
'''
def sha(x):return hashlib.sha256(x).hexdigest()
def create(candidate,vectors,screenshot,out):
    html=(candidate/'candidate.html').read_bytes();disk=(candidate/'APPS32.IMG').read_bytes();assert sha(html)==HTML_PIN and sha(disk)==DISK_PIN
    image=screenshot.read_bytes();assert image.startswith(b'\x89PNG\r\n\x1a\n')
    files={'START-HIER.txt':README.encode(),'Atlas16-BootMode.html':html,'APPS32.IMG':disk,'ATLAS.CONF':b'BOOT_MODE=DESKTOP\n','Screenshot-Boot-Desktop.png':image}
    for n in ('desktop.img','text.img','invalid.img'):files[n]=(vectors/n).read_bytes()
    files['SHA256SUMS']=''.join(f'{sha(data)}  {name}\n' for name,data in sorted(files.items())).encode()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in files.items():
            info=zipfile.ZipInfo(name,date_time=(2026,12,30,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,data)
    with zipfile.ZipFile(out) as z:assert z.testzip() is None and set(z.namelist())==set(files) and all(z.read(n)==d for n,d in files.items())
    print('PASS 9-member exact PC preview',sha(out.read_bytes()),out.stat().st_size)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('vectors',type=Path);p.add_argument('screenshot',type=Path);p.add_argument('out',type=Path);a=p.parse_args();create(a.candidate,a.vectors,a.screenshot,a.out)
