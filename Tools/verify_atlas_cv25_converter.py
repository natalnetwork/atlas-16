#!/usr/bin/env python3
"""Pinned private-workspace CV25 converter help/version smoke only.
No vendor conversion, no hardware, no user handoff is executed here.
"""
import argparse,hashlib,json,subprocess,tempfile
from pathlib import Path
COMMIT='35abb4f1cedc94b17b8771b39b66ff4047fe35d1'
# GitHub tree blobs from the official 25.1 Standard GSRD U-Boot pin.
SOURCES={
 'cv_bsp_generator.py':(3515,'aff597d3978831a90cc2ca4cd58e5acf32981ebd','9a5b1f0e1569dc427432f74b44a2b38e5ec8d3535ea0acab138f2da01a03cdf8'),
 'doc.py':(6735,'86c5726c5f1c5e3980501288839f59f069ddf47d','9e0ca8fc9df77f4e7644ee46b83ef2c33751dc122eb5d5d472efea34d20499ce'),
 'emif.py':(23899,'143bd2da55015ee6debed1d1da5bd907295aa6ac','a5b311d442f4f9413e2e8b1adc7235d082f17085604e9358f1ee65d88483c57c'),
 'hps.py':(20855,'d702c5b4891c376d541377680358efe25f9a716d','5aaa9335bf6b8ceb81ac7f238471ea127756c5301aaaa639905465d825e7cd91'),
 'iocsr.py':(8433,'a6ff5dfd8291bdd90beb6d4bc3aa0f251c558d06','8d65d7a6f2c77b92455ca779a90c4518724c1106e19417e9215a2abe505d243b'),
 'model.py':(3691,'c30d6246cc4f811c58d9fede04e535ea597dfc26','cf7977c1afb91c34af2d2478cd73fc5bd5b9db00790681cf68ca8ad73847e4b7'),
 'renderer.py':(8406,'0ab1e2f2df29eb858a1f2dbd1a06423bcc54bf03','f55b5d30cd146ecb006774c92b05fa6519f9c413973654d43a74a990eea659d2'),
 'streamer.py':(3132,'19c30aced6a40dfd2a04f802eb48fdac16b4d17e','2f3a816795932bcfa80ac1087d496a973a30f76b6ee4237f4de26527067b6625'),
 'xmlgrok.py':(930,'fae1d745bfd3d5e51564a120d4ebd055bc4c4433','57d17d8b4403f3c46674207a2dfeb2a71eb425f51272732450f2aef5ea5e3a77')}
PACKAGES={
 'python2.7-minimal_2.7.18-8+deb11u1_amd64.deb':(1301072,'44f0cdc1a343303d31c55fcb3a6402cfe326adf749ec30e375e6e0c0c5f7c1f7'),
 'libpython2.7-minimal_2.7.18-8+deb11u1_amd64.deb':(397032,'85833c92314011b89bbead6f9a5a7a360b5ee4f9b95e001225afead4ebf9f7d3'),
 'libpython2.7-stdlib_2.7.18-8+deb11u1_amd64.deb':(1863736,'3e627d6d8992b853e000b8a4c09dda613fb767cdb711a2eac20ebc9f867b593c')}
def require(ok,message):
 if not ok:raise ValueError(message)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read_exact(root,name,n):
 root=Path(root);require(root.is_dir() and not root.is_symlink(),'invalid source root')
 p=root/name;require(p.is_file() and not p.is_symlink() and p.stat().st_size==n,'missing/changed bounded file '+name)
 with p.open('rb') as f:raw=f.read(n+1)
 require(len(raw)==n,'wrong actual file length '+name);return raw

def verify_sources(root):
 root=Path(root);require(root.is_dir() and not root.is_symlink(),'invalid converter source root')
 names={p.name for p in root.iterdir()};require(set(SOURCES)<=names<=set(SOURCES)|{'PINNED-SHA256.json'},'unexpected converter module or extra entry')
 result={}
 for name,(n,git,h) in SOURCES.items():
  raw=read_exact(root,name,n);require(sha(raw)==h and hashlib.sha1(f'blob {n}\0'.encode()+raw).hexdigest()==git,'wrong exact vendor source '+name);result[name]=raw
 return result

def verify_runtime_packages(root):
 result={}
 for name,(n,h) in PACKAGES.items():
  raw=read_exact(root,name,n);require(sha(raw)==h,'wrong exact interpreter package '+name);result[name]=raw
 return result

def smoke(source,packages):
 files=verify_sources(source);debs=verify_runtime_packages(packages)
 with tempfile.TemporaryDirectory(prefix='atlas-cv25-verified-') as td:
  d=Path(td);src=d/'src';src.mkdir();root=d/'runtime';root.mkdir();work=d/'work';work.mkdir()
  for n,b in files.items():(src/n).write_bytes(b)
  for n,b in debs.items():
   p=d/n;p.write_bytes(b);subprocess.run(['/usr/bin/dpkg-deb','-x',str(p),str(root)],check=True,timeout=60)
  python=root/'usr/bin/python2.7';env={'PATH':'/usr/bin:/bin','LC_ALL':'C','HOME':str(work),'PYTHONHOME':str(root/'usr'),'PYTHONDONTWRITEBYTECODE':'1'}
  ver=subprocess.run([str(python),'-V'],cwd=work,env=env,check=True,capture_output=True,text=True,timeout=15);py=(ver.stdout+ver.stderr).strip();require(py=='Python 2.7.18','wrong interpreter')
  cmd=[str(python),'-B','-s',str(src/'cv_bsp_generator.py')]
  v=subprocess.run(cmd+['--version'],cwd=work,env=env,check=True,capture_output=True,text=True,timeout=15);require(v.stdout.strip()=='cv_bsp_generator.py 1.0' and not v.stderr,'unexpected converter version')
  h=subprocess.run(cmd+['--help'],cwd=work,env=env,check=True,capture_output=True,text=True,timeout=15);require('-i INPUTDIR, --input-dir=INPUTDIR' in h.stdout and '-o OUTPUTDIR, --output-dir=OUTPUTDIR' in h.stdout and not h.stderr,'unexpected converter CLI')
  require(not any(work.iterdir()) and {p.name for p in src.iterdir()}==set(SOURCES),'help smoke wrote unexpected files')
  require(all(sha((src/n).read_bytes())==SOURCES[n][2] for n in files),'source modified during smoke')
  return {'commit':COMMIT,'python_version':py,'version':v.stdout.strip(),'sources':{n:{'size':x[0],'git_blob_sha1':x[1],'sha256':x[2]} for n,x in SOURCES.items()},
          'runtime_packages':{n:{'size':x[0],'sha256':x[1]} for n,x in PACKAGES.items()},'help_smoke_pass':True,'vendor_conversion_executed':False,'boot_qualified':False,'physical_access_allowed':False}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('packages',type=Path);a=p.parse_args();print(json.dumps(smoke(a.source,a.packages),sort_keys=True,indent=2))
