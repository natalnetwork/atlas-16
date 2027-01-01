#!/usr/bin/env python3
"""Build a small source-only recovery script from a verified fit kit.

The recipient already has the three exact input archives. Match every file
against them by digest; never embed generated Qsys, PLL or vendor files.
The emitted script recreates the byte-identical issued ZIP and unpacks it.
"""
import argparse,base64,hashlib,json,tarfile,zipfile,zlib
from pathlib import Path
NAME='Atlas16-Document45-HID-Fit'
def sha(b):return hashlib.sha256(b).hexdigest()
def sources(p):
 if p.suffix=='.zip':
  with zipfile.ZipFile(p) as z:return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
 with tarfile.open(p,'r:gz') as t:return {m.name:t.extractfile(m).read() for m in t if m.isfile()}
def generate(fit,inputs,out):
 index={};inventory=[]
 for i,p in enumerate(inputs):
  inventory.append([p.name,sha(p.read_bytes())])
  for n,b in sources(p).items():index.setdefault(sha(b),(i,n))
 with zipfile.ZipFile(fit) as z:
  rows={}
  for n in z.namelist():
   b=z.read(n);h=sha(b);ref=index.get(h)
   if ref is None:
    assert not n.startswith(tuple(NAME+'/'+x for x in ('qsys/','pll_system/','pll/'))),n
    assert n.endswith(('.sv','.json','.py','.qsf','.qpf','.sh','.txt','SOURCE-SHA256SUMS','.bin')) and not any(v in b for v in (b'lib'+b'file_',b'/work'+b'space/',b'/home/',b'Senti'+b'nel_')),n
    rows[n]=[h,None,base64.b64encode(b).decode()]
   else:rows[n]=[h,*ref]
  # Pin full archive SHA and every reconstructed member.
 payload=base64.b64encode(zlib.compress(json.dumps([sha(fit.read_bytes()),inventory,rows],separators=(',',':')).encode(),9)).decode()
 out.write_text(HEADER+'PAYLOAD=(\n'+''.join(repr(payload[i:i+100])+'\n' for i in range(0,len(payload),100))+')\n'+BODY)
 print('Recovery script bytes',out.stat().st_size,'target ZIP SHA',sha(fit.read_bytes()))
HEADER='''#!/usr/bin/env python3
"""Atlas16 45 MHz Fit: recreate the exact reviewed source package locally.

Uses only the three archives already downloaded or generated on your PC.
No network, no vendor generation, no FPGA programming. Python 3 standard library.
"""
import argparse,base64,hashlib,json,tarfile,zipfile,zlib
from pathlib import Path
'''
BODY='''
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--downloads',type=Path,default=Path.home()/'Downloads')
 a=p.parse_args();root=a.downloads.resolve(strict=True)
 target,inventory,rows=json.loads(zlib.decompress(base64.b64decode(PAYLOAD)))
 files=[]
 for name,h in inventory:
  found=[]
  for f in [root/name,*root.glob('Atlas16-Document45-Qsys*/'+name)]:
   if f.is_file() and not f.is_symlink() and sha(f.read_bytes())==h:found.append(f)
  if not found:raise SystemExit('Fehlende oder abweichende Originaldatei: '+name)
  files.append(found[0])
 name='Atlas16-Document45-HID-Fit';out=root/(name+'.zip');dest=root/name
 if out.exists() or dest.exists():raise SystemExit('Vorhandenes Ergebnis nicht ueberschreiben: '+str(out)+' / '+str(dest))
 archives=[zipfile.ZipFile(files[0]),tarfile.open(files[1],'r:gz'),tarfile.open(files[2],'r:gz')]
 try:
  with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
   for n,(h,i,v) in sorted(rows.items()):
    if i is None:b=base64.b64decode(v)
    elif i==0:b=archives[i].read(v)
    else:
     f=archives[i].extractfile(v)
     if f is None:raise SystemExit('Fehlender Eintrag: '+v)
     with f:b=f.read()
    if sha(b)!=h:raise SystemExit('Abweichender Quelldatei-Hash: '+n)
    info=zipfile.ZipInfo(n,(2027,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
 finally:
  for r in archives:r.close()
 if sha(out.read_bytes())!=target:raise SystemExit('ZIP-Hash abweichend: '+str(out))
 with zipfile.ZipFile(out) as z:
  if z.testzip() is not None:raise SystemExit('ZIP-Pruefung fehlgeschlagen')
  z.extractall(root)
 print('PASS: identisches Fit-Paket',target)
 print('Naechster Schritt: cd "'+str(dest)+'" && bash build.sh')
if __name__=='__main__':main()
'''
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('fit',type=Path);p.add_argument('r2',type=Path);p.add_argument('qsys',type=Path);p.add_argument('pll',type=Path);p.add_argument('out',type=Path)
 a=p.parse_args();generate(a.fit,[a.r2,a.qsys,a.pll],a.out)
