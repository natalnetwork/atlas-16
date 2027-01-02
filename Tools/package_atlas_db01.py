#!/usr/bin/env python3
"""Native numeric database kit, preserving the exact preceding Sheet disk."""
import argparse,base64,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'Software/tools'),str(ROOT/'Software/sdk')]
from atlasfs import parse_image,update_copy
from atlas_basic_app import compile_app
from package_atlas_sheet01 import KIT as BASE,sha,require
BASE_SHA='3faf39eaad4b500a74dfb4aac4887a1f549d07170ea77d62fcd03c5960f84e7d'
KIT='AtlasDB-0.1-Testkit/'
START="""ATLAS16 – AtlasDB 0.1, erste kleine relationale Datenbank
PC-Emulator, kein FPGA-Update. Daten sind flüchtig.

1. ZIP in neuen Ordner entpacken.
2. Atlas16-DB-Test.html im Browser öffnen und Start klicken.
3. RUN DB.ATX in der Atlas-Konsole eingeben.

Zwei Tabellen mit je drei nummerierten Datensätzen (1..3).
Parent enthält einen Ganzzahlwert (-999..999). Child enthält einen
eigenen Wert und einen Fremdschlüssel auf einen existierenden Parent.
T wechselt die Tabelle; N/P wechseln zur nächsten/vorigen Zeile.
E beginnt Wert-Eingabe, Enter übernimmt. Q verwirft. R im Child
wählt 1, 2 oder 3 als Fremdschlüssel, Enter übernimmt.
Ein gültiger Fremdschlüssel erzeugt ggf. einen neuen Child-Datensatz.
D löscht; Parent mit abhängigen Child-Zeilen darf nicht gelöscht werden.

BEISPIEL: Parent 1 mit E-12, Enter belegen. N, E34, Enter.
T wechselt zu Child 1. R1, Enter; E7, Enter.
Die Zahlen in der Wertezeile sind Child-Wert 7, Fremdschlüssel 1,
verknüpfter Parent-Wert -12. Ändert sich Parent, ändert sich Join.
N, R2, Enter; E8, Enter. T, N, D: IN USE, Parent 2 ist referenziert.
F1 schaltet in GUI. "Table" wechselt die Tabelle, N/P die Zeile.
Child 2 löschen, danach Parent 2. Esc schließt die App.

Fehler: IN USE = Parent wird referenziert, NO PARENT = Fremdschlüssel
ungültig, EMPTY = kein Child zur Bearbeitung, RANGE = Eingabe zu groß.
EMPTY neben Wert 0 bedeutet leere Zeile, nicht gespeicherter Nullwert.
Die App ist eine native Lernanwendung, keine allgemeine SQL-Datenbank.
Keine Speicherung, keine dynamischen Schemata, kein CSV/ODB-Import.
Atlas Sheet und bisherige 94 Disketteneinträge bleiben erhalten.
RUN SHEET.ATX ist weiterhin möglich; siehe SHEET-START.txt.
"""
def package(base,out):
    require(not out.exists() and not out.is_symlink(),'output exists')
    require(sha(base.read_bytes())==BASE_SHA,'wrong exact Sheet 0.1 kit')
    with zipfile.ZipFile(base) as z:
        require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())) and
                all(n.startswith(BASE) and '..' not in n.split('/') for n in z.namelist()),'archive contents')
        f={n.removeprefix(BASE):z.read(n) for n in z.namelist()}
    require(f.pop('SHA256SUMS.txt').decode().splitlines()==[f'{sha(b)}  {n}' for n,b in sorted(f.items())],'base manifest')
    old=f['BASICCC.IMG'];before={e.name:e.data for e in parse_image(old).entries}
    require(len(before)==94 and 'DB.ATX' not in before and 'SHEET.ATX' in before,'base disk')
    source=(ROOT/'Software/sdk/DB.BAS').read_bytes()
    raw=compile_app(source.decode('ascii'),compact_bounds=True)
    require(len(raw)==4088,'unexpected DB image')
    disk=update_copy(old,{'DB.ATX':raw})
    require({e.name:e.data for e in parse_image(disk).entries}==dict(before,**{'DB.ATX':raw}),'disk changed')
    html=f.pop('Atlas16-Sheet-Test.html')
    require(html.count(base64.b64encode(old))==1,'runtime binding')
    f['Atlas16-DB-Test.html']=html.replace(base64.b64encode(old),base64.b64encode(disk),1)
    f['BASICCC.IMG']=disk
    f['SHEET-START.txt']=f['START-HIER.txt'].replace(b'Atlas16-Sheet-Test.html',b'Atlas16-DB-Test.html')
    f['START-HIER.txt']=START.encode()
    f['examples/DB.BAS']=source;f['examples/DB.ATX']=raw
    f['SHA256SUMS.txt']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(f.items())).encode()
    with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for n,b in sorted(f.items()):
            info=zipfile.ZipInfo(KIT+n,date_time=(2027,1,2,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
            z.writestr(info,b,compresslevel=9)
    return sha(out.read_bytes())
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('base',type=Path);a.add_argument('out',type=Path);x=a.parse_args()
    print('SHA256',package(x.base,x.out))
