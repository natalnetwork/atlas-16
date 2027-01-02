#!/usr/bin/env python3
"""Build a standalone PC-only BASIC compiler kit retaining the SDK32 guest."""
import argparse,base64,hashlib,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'Software/tools'),str(ROOT/'Software/sdk'),str(ROOT/'Tools')]
from atlasfs import parse_image,update_copy
from atlas_basic_06 import compile_source
from atlas_program import run,ProgramError
SDK_SHA='49e9c195fd22e5977923624c9ddb3a8ae27a82dd79dca52c15b3fb32af53d69a'
DISK_SHA='3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51'
HTML_SHA='90749a4037bdc62a7be8fc3ee37c46a1f069380d8c727a54feaf7109cf690fbb'
BASE='Atlas-Native-App-SDK-0.32/'
KIT='Atlas-BASIC-Compiler-0.6-Testkit/'
EXAMPLES={
 'BCHELLO':('HELLO.BAS',42,b'HELLO ATLAS16\n'),
 'BCCOUNT':('COUNT.BAS',42,b'0\n1\n2\n30\n4\n'),
 'BCDIV':('DIVDEMO.BAS',42,b'4\n-4\n9\n'),
 'BCMOD':('MOD.BAS',42,b'1\n-1\n1\n4\n6\n'),
 'BCFOR':('FORDEMO.BAS',5,b'Atlas BASIC\n1\n3\n5\nDONE\n'),
 'BCZERO':('DIVZERO.BAS',None,None),
 'BCSTEP0':('FORZERO.BAS',None,None),
}
START="""ATLAS16 — BASIC Batch-Crosscompiler 0.6
Nur PC/Offline-Emulator. Kein FPGA-Flash, keine SOF/RBF-Datei.
Der Browser-Gast ist weiterhin der geprüfte Runtime-0.38-ROM-Stand.

1. ZIP in ein neues Verzeichnis entpacken.
2. Atlas16-BASIC-Compiler-Test.html öffnen und auf Start klicken.
   BASICCC.IMG enthält die bisherigen SDK32-Dateien und sieben neue
   kompilierte ATX2-Beispiele; es wird automatisch eingebunden.
3. In der Atlas-Konsole nacheinander eingeben:
       RUN BCHELLO.ATX   -> HELLO ATLAS16; RUN OK 0x002A
       RUN BCCOUNT.ATX   -> 0,1,2,30,4; RUN OK 0x002A
       RUN BCDIV.ATX     -> 4,-4,9; RUN OK 0x002A
       RUN BCMOD.ATX     -> 1,-1,1,4,6; RUN OK 0x002A
       RUN BCFOR.ATX     -> Atlas BASIC,1,3,5,DONE; RUN OK 0x0005
   Die Ausgaben stehen jeweils auf einzelnen Zeilen.
   Optional: RUN BCZERO.ATX / RUN BCSTEP0.ATX -> Fehler,
   vorher vorgemerkte Ausgabe wird nicht veröffentlicht.
   ATX2 meldet hier generisch einen Stackfehler; der native
   BASIC-Interpreter liefert eigene spezifische Fehlercodes.

EIGENE PROGRAMME KOMPILIEREN (PC, Python 3):
4. Neue Datei WELT.BAS mit dem Editor deiner Wahl, z.B.:
       FOR A = 1 TO 5 STEP 2
         PRINT A * 10
       NEXT A
       EXIT 42
5. Im Terminal dieses entpackten Ordners:
       python3 sdk/atlas_basic.py WELT.BAS WELT.ATX
       python3 sdk/atlasfs.py copy BASICCC.IMG MYDISK.IMG WELT.ATX=WELT.ATX
   Unter Windows ggf. py -3 statt python3.
   Es werden neue Dateien erzeugt: vorhandene Dateien nie überschreiben.
6. Im Browser beim AtlasFS-Abbild MYDISK.IMG auswählen, erneut Start.
   In der Konsole RUN WELT.ATX (10,30,50; RUN OK 0x002A).
   Der ursprüngliche Datenträger bleibt unverändert.

Das ist ein PC-Crosscompiler, kein nativer On-Device-Compiler.
BASIC COUNT.BAS ist nach wie vor der native Interpreter;
RUN BCCOUNT.ATX führt dagegen das vorab kompilierte ATX2 aus.
APP-Compiler und Desktop-ROM bleiben unverändert. Separate
Sprachreferenzen mit Grenzen und CPU-Simulationsmessungen stehen
unter Handbuch/. Kein physischer Hardware-Abnahmestand.
"""
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def package(sdk,out):
 require(not out.exists() and not out.is_symlink(),'output exists; refusing overwrite')
 require(sha(sdk.read_bytes())==SDK_SHA,'wrong SDK32 source')
 with zipfile.ZipFile(sdk) as z:
  old=z.read(BASE+'APPS32.IMG');html=z.read(BASE+'Atlas16-Desktop-Runtime-0.38.html')
 require(sha(old)==DISK_SHA and sha(html)==HTML_SHA,'SDK32 components changed')
 original={e.name:e.data for e in parse_image(old).entries}
 require(len(original)==84,'SDK32 entries')
 files={};updates={}
 for name,(source,value,output) in EXAMPLES.items():
  src=(ROOT/'Software/sdk'/source).read_bytes()
  raw=compile_source(src.decode('ascii'))
  if value is None:
   try:run(raw,api=True)
   except ProgramError as exc:require(exc.code=='ATX_STACK','fault code')
   else:raise ValueError('fault unexpectedly ran')
  else:
   r=run(raw,api=True);require((r.value,r.output)==(value,output),'wrong compiled output')
  files['examples/'+name+'.BAS']=src
  files['examples/'+name+'.ATX']=raw
  updates[name+'.ATX']=raw
 disk=update_copy(old,updates)
 retained={e.name:e.data for e in parse_image(disk).entries}
 require(retained==dict(original,**updates),'original entries or new programs drifted')
 require(html.count(base64.b64encode(old))==1 and html.count(b'APPS32')==5,'unexpected runtime binding')
 runtime=html.replace(b'APPS32',b'BASICCC').replace(base64.b64encode(old),base64.b64encode(disk),1)
 require(runtime.count(base64.b64encode(disk))==1,'new runtime data binding')
 files.update({'Atlas16-BASIC-Compiler-Test.html':runtime,'BASICCC.IMG':disk,
               'START-HIER.txt':START.encode('utf-8'),
               'ATLAS.CONF':b'DEFAULT_PARTITION=BASICCC.IMG\nAUTO_MOUNT=1\n'})
 for name in ('atlas_basic.py','atlas_basic_app.py','atlas_os_api.py'):
  frozen={'atlas_basic.py':'atlas_basic_06.py','atlas_basic_app.py':'atlas_basic_app_010.py'}.get(name,name)
  files['sdk/'+name]=(ROOT/'Software/sdk'/frozen).read_bytes()
 files['sdk/atlasfs.py']=(ROOT/'Software/tools/atlasfs.py').read_bytes()
 for name in ('atlas_basic_batch_mul_v1.md','atlas_basic_batch_mul_optimized_v1.md',
              'atlas_basic_batch_div_v1.md','atlas_basic_batch_for_v1.md',
              'atlas_basic_batch_mul_cycles_v1.json','atlas_basic_batch_mul_optimized_cycles_v1.json',
              'atlas_basic_batch_div_cycles_v1.json','atlas_basic_batch_for_cycles_v1.json'):
  files['Handbuch/'+name]=(ROOT/'Spec'/name).read_bytes()
 files['SHA256SUMS.txt']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(files.items())).encode()
 with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,b in sorted(files.items()):
   i=zipfile.ZipInfo(KIT+n,date_time=(2027,1,2,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED
   i.external_attr=0o100644<<16
   z.writestr(i,b,compresslevel=9)
 return sha(out.read_bytes())
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('sdk',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 print('SHA256',package(a.sdk,a.out))
if __name__=='__main__':main()
