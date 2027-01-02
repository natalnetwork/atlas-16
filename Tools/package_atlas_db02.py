#!/usr/bin/env python3
"""Exact prior DB kit plus the native foreign-key query prototype."""
import argparse,base64,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'Software/tools'),str(ROOT/'Software/sdk')]
from atlasfs import parse_image,update_copy
from atlas_basic_app import compile_app
from package_atlas_db01 import KIT as BASE,sha,require
BASE_SHA='a140fef351c8a702a605d4875af3c0ddc90b55d8eac1f6b4b579bad96694b361'
IMAGE_SHA='160a86658e44b5ea1a449d5d78ee8baca30d8190fba9fd14f5f080b7e7761b16'
KIT='AtlasDB-0.2-Testkit/'
START="""ATLAS16 – AtlasDB 0.2: native relationale Lernanwendung
Keine FPGA-Programmierung. Daten sind noch flüchtig.

ZIP entpacken, Atlas16-DB-Test.html im PC-Browser öffnen, Start klicken.
RUN DB2.ATX startet die neue Datenbank. RUN DB.ATX bleibt verfügbar.
Die alte Version ist bei einfachen Vorgängen etwas schneller.
RUN SHEET.ATX startet die Tabellenkalkulation.

T (oder GUI Table) wechselt Tabelle, N/P die Zeile, E Wert eingeben,
R im Child wählt Fremdschlüssel 1..3, Enter übernimmt, Q verwirft.
D löscht; IN USE bedeutet ein Child verweist auf diesen Parent.
F1 schaltet Text/Grafik um; Esc beendet.

NEU: J auf einem Parent zeigt den ersten zugehörigen Child.
J aus diesem Child sucht den nächsten mit demselben Fremdschlüssel,
überspringt fremde Zeilen und meldet am Ende NO MATCH ohne Änderung.
Wertezeile: eigener Wert, Fremdschlüssel, verknüpfter Parent-Wert.

BEISPIEL:
Parent 1 E11 Enter; N E22 Enter. T wechselt Child.
R1 Enter E7 Enter; N R2 Enter E8 Enter; N R1 Enter E9 Enter.
T zurück zu Parent 1; J zeigt Child 1, J zeigt Child 3, J meldet
NO MATCH. T N J zeigt Child 2 (Parent 2).
Die Datenbank besitzt je drei feste nummerierte Zeilen, Ganzzahlen
-999..999, Primär-/Fremdschlüssel, CRUD und Query/Join auf dem
Gast. Kein allgemeines SQL, keine ODB- oder Gast-Speicherfunktion.
PC-Referenz für CSV/ADB1 separat im Entwicklungsquellcode.
Vorherige 95 Disketteneinträge bleiben bytegenau erhalten.
"""
def package(base,out):
    require(not out.exists() and not out.is_symlink(),'output exists')
    require(sha(base.read_bytes())==BASE_SHA,'wrong exact DB 0.1 kit')
    with zipfile.ZipFile(base) as z:
        require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())) and all(n.startswith(BASE) and '..' not in n.split('/') for n in z.namelist()),'archive')
        f={n.removeprefix(BASE):z.read(n) for n in z.namelist()}
    require(f.pop('SHA256SUMS.txt').decode().splitlines()==[f'{sha(b)}  {n}' for n,b in sorted(f.items())],'manifest')
    old=f['BASICCC.IMG'];prior={e.name:e.data for e in parse_image(old).entries}
    require(len(prior)==95 and 'DB.ATX' in prior and 'SHEET.ATX' in prior,'base disk')
    src=(ROOT/'Software/sdk/DB2.BAS').read_bytes();raw=compile_app(src.decode('ascii'),compact_bounds=True,compact_formatter=True)
    require(len(raw)==4096 and sha(raw)==IMAGE_SHA,'DB2 executable fingerprint')
    disk=update_copy(old,{'DB2.ATX':raw})
    require({e.name:e.data for e in parse_image(disk).entries}==dict(prior,**{'DB2.ATX':raw}),'disk changed')
    html=f['Atlas16-DB-Test.html'];require(html.count(base64.b64encode(old))==1,'runtime binding')
    f['Atlas16-DB-Test.html']=html.replace(base64.b64encode(old),base64.b64encode(disk),1)
    f['BASICCC.IMG']=disk
    f['DB01-START.txt']=f['START-HIER.txt'];f['START-HIER.txt']=START.encode()
    f['examples/DB2.BAS']=src;f['examples/DB2.ATX']=raw
    compiler_hashes={'atlas_basic.py':'2ae1289937a8f95b9cec527efe44b2ce7f03832bf6d0de92416c679d798296b3',
        'atlas_basic_app.py':'35c5dcc0140ee8ca90d06aa47d67d0a73a7cf05f4d8b8900e3459d15833b8e78'}
    for n,digest in compiler_hashes.items():
        data=(ROOT/'Software/sdk'/n).read_bytes()
        require(sha(data)==digest,'DB2 kit requires pinned compiler source')
        f['sdk/'+n]=data
    f['SHA256SUMS.txt']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(f.items())).encode()
    with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for n,b in sorted(f.items()):
            i=zipfile.ZipInfo(KIT+n,date_time=(2027,1,2,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16
            z.writestr(i,b,compresslevel=9)
    return sha(out.read_bytes())
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('base',type=Path);a.add_argument('out',type=Path);x=a.parse_args()
    print('SHA256',package(x.base,x.out))
