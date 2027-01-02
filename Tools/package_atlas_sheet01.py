#!/usr/bin/env python3
"""Standalone Atlas Sheet prototype kit; unchanged native SDK32 guest ROM."""
import argparse,base64,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'Software/tools'),str(ROOT/'Software/sdk')]
from atlasfs import parse_image,update_copy
from atlas_basic_app_011 import compile_app
from package_atlas_basic_compiler07 import KIT as BASE,sha,require
BASE_SHA='b3318ed93a602ac3482524acf10f22dc584da7596dee2f9a3b5bcd8fdb8c6a89'
KIT='Atlas-Sheet-0.1-Testkit/'
START="""ATLAS16 — Atlas Sheet 0.1 (erste Tabellenkalkulation)
PC-Emulator, keine FPGA-Programmierung. Keine ODS- oder Dauer-Speicherfunktion.
Die bisherige BASIC-0.7-Diskette bleibt mit ihren 93 Einträgen unverändert;
nur SHEET.ATX kommt in die Kopie.

1. ZIP in einen neuen Ordner entpacken.
2. Atlas16-Sheet-Test.html im Browser öffnen, Start klicken.
3. In der Atlas-Konsole RUN SHEET.ATX eingeben.
   Der Textmodus zeigt neun Zellen: 1 bis 9 entsprechen A bis I.
   N / P wählen die nächste / vorige Zelle.
   E beginnt eine Zahleneingabe, z.B. 12 oder -3 (bis 999), Enter überträgt.
   = beginnt eine Formel, z.B. =A+B oder =A-B; Enter überträgt.
   Q verwirft die aktuelle Eingabe. Stufe 6 bedeutet zu große Eingabe.
   ERROR bedeutet einen Kreisbezug, einen abhängigen Fehler oder
   ein Formelresultat außerhalb -9999..9999. Andere Zellen bleiben erhalten.

BEISPIEL:
   E12, Enter. N, E7, Enter. N, =A+B, Enter.
   Die ersten drei Zellen zeigen 12, 7 und 19.
   F1 schaltet in die grafische Ansicht und zurück, dieselben Daten bleiben.
   Dort das erste Feld (1) anklicken, E20, Enter: C zeigt 27.
   Die drei Zahlen unter der Titelleiste sind Zelle, Eingabestufe,
   Eingabewert. Esc beendet die Anwendung.

Achtung: Prototyp. Neun Ganzzahlzellen; Addition/Subtraktion mit Bezügen,
keine vollständige Tabellenkalkulation, keine ODS-Kompatibilität oder
Speicherung. Beim Schließen geht der Arbeitsstand verloren.
Alle Programme der BASIC-0.7-Diskette bleiben erhalten.

QUELLCODE:
   examples/SHEET.BAS (Atlas BASIC App, echter ATX3-Gast).
   python3 sdk/atlas_basic.py --app --compact-bounds examples/SHEET.BAS MYAPP.ATX
   python3 sdk/atlasfs.py copy BASICCC.IMG MYDISK.IMG MYAPP.ATX=MYAPP.ATX
   MYDISK.IMG beim AtlasFS-Abbild auswählen, neu Start, RUN MYAPP.ATX.
   Der Compiler läuft auf dem PC; keine neuen ROM-Befehle nötig.
"""
def package(base,out):
 require(not out.exists() and not out.is_symlink(),'output exists')
 require(sha(base.read_bytes())==BASE_SHA,'wrong exact BASIC 0.7 kit')
 with zipfile.ZipFile(base) as z:
  require(z.testzip() is None and all(n.startswith(BASE) and '..' not in n.split('/') for n in z.namelist()),'archive contents')
  files={n.removeprefix(BASE):z.read(n) for n in z.namelist()}
 manifest=files.pop('SHA256SUMS.txt').decode().splitlines()
 require(manifest==[f'{sha(b)}  {n}' for n,b in sorted(files.items())],'base manifest')
 old=files['BASICCC.IMG'];before={e.name:e.data for e in parse_image(old).entries}
 require(len(before)==93 and 'SHEET.ATX' not in before,'base disk')
 source=(ROOT/'Software/sdk/SHEET.BAS').read_bytes();raw=compile_app(source.decode('ascii'),compact_bounds=True)
 require(len(raw)==4088,'unexpected sheet code size')
 disk=update_copy(old,{'SHEET.ATX':raw})
 require({e.name:e.data for e in parse_image(disk).entries}==dict(before,**{'SHEET.ATX':raw}),'disk changed')
 html=files.pop('Atlas16-BASIC-Compiler-Test.html')
 require(html.count(base64.b64encode(old))==1,'base runtime binding')
 files['Atlas16-Sheet-Test.html']=html.replace(base64.b64encode(old),base64.b64encode(disk),1)
 files['BASICCC.IMG']=disk;files['START-HIER.txt']=START.encode()
 files['examples/SHEET.BAS']=source;files['examples/SHEET.ATX']=raw
 for n,frozen in (('atlas_basic.py','atlas_basic_08.py'),('atlas_basic_app.py','atlas_basic_app_011.py')):
  files['sdk/'+n]=(ROOT/'Software/sdk'/frozen).read_bytes()
 files['SHA256SUMS.txt']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(files.items())).encode()
 with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,b in sorted(files.items()):
   i=zipfile.ZipInfo(KIT+n,date_time=(2027,1,2,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,b,compresslevel=9)
 return sha(out.read_bytes())
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('base',type=Path);a.add_argument('out',type=Path);args=a.parse_args()
 print('SHA256',package(args.base,args.out))
if __name__=='__main__':main()
