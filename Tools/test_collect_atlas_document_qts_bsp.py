"""Synthetic evidence fixtures; never claim BSP or physical verification."""
import argparse,hashlib,json,tempfile,zipfile,stat
from pathlib import Path
from collect_atlas_document_qts_bsp import inspect,collect,review_archive,PROJECT_FILES,BSP_FILES,HANDOFF_FILES,TOP,QSYS,MAX_FILE
from prepare_file_document_continuity_board import derive

def reject(fn):
 try:fn()
 except (ValueError,OSError,zipfile.BadZipFile):return
 raise AssertionError('unsafe evidence accepted')
def put(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
def main():
 p=argparse.ArgumentParser();p.add_argument('--actual',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);project=d/'project';bsp=d/'bsp';derive(project);bsp.mkdir()
  put(project/'atlas_file_document_hps.sopcinfo',b'<synthetic/>')
  put(project/'doc.qpf',b'PROJECT_REVISION = "doc"\n');put(project/'doc.qsf',f'set_global_assignment -name TOP_LEVEL_ENTITY {TOP}\n'.encode())
  for n in BSP_FILES:put(bsp/n,b'/* synthetic input */\n')
  handoff=project/'hps_isw_handoff'/'hps_0';handoff.mkdir(parents=True)
  for n in HANDOFF_FILES:put(handoff/n,b'/* synthetic input */\n')
  result=inspect(project,bsp,'doc','doc');assert result['complete'] and not result['physical_access_allowed'] and not result['boot_qualified']
  ray=d/'evidence.zip';m=collect(project,bsp,'doc','doc',ray);assert m==review_archive(ray)
  second=d/'second.zip';collect(project,bsp,'doc','doc',second);assert ray.read_bytes()==second.read_bytes()
  assert inspect(project,bsp,'doc','doc')['inventory_sha256']==m['inventory_sha256']
  with zipfile.ZipFile(ray) as z:entries={n:z.read(n) for n in z.namelist()}
  def archive_variant(name,changed):
   x=d/(name+'.zip')
   with zipfile.ZipFile(x,'w',zipfile.ZIP_DEFLATED) as z:
    for n,b in changed.items():z.writestr(n,b)
   reject(lambda:review_archive(x))
  name='bsp/generated/pll_config.h';mut=dict(entries);mut[name]+=b'x';archive_variant('changed-hash',mut)
  mut=dict(entries);mut.pop(name);archive_variant('missing-file',mut)
  mut=dict(entries);mut['project/extra.sof']=b'not allowed';archive_variant('extra-program',mut)
  mut=dict(entries);mut['../escape']=b'no';archive_variant('traversal',mut)
  mut=dict(entries);m2=json.loads(mut['MANIFEST.json']);m2['physical_access_allowed']=True;mut['MANIFEST.json']=json.dumps(m2).encode();archive_variant('false-authority',mut)
  mut=dict(entries);m2=json.loads(mut['MANIFEST.json']);m2['inventory_sha256']='0'*64;mut['MANIFEST.json']=json.dumps(m2).encode();archive_variant('wrong-inventory',mut)
  mut=dict(entries);m2=json.loads(mut['MANIFEST.json']);m2['physical_access_allowed']=0;mut['MANIFEST.json']=json.dumps(m2,sort_keys=True,indent=2).encode()+b'\n';archive_variant('wrong-flag-type',mut)
  mut=dict(entries);mut['MANIFEST.json']=mut['MANIFEST.json'].replace(b'"schema": 1',b'"schema": 1, "schema": 1');archive_variant('duplicate-manifest-key',mut)
  zpath=d/'duplicate.zip'
  with zipfile.ZipFile(zpath,'w') as z:
   for n,b in entries.items():z.writestr(n,b)
   z.writestr(name,b'bad')
  reject(lambda:review_archive(zpath))
  zpath=d/'link.zip'
  with zipfile.ZipFile(zpath,'w') as z:
   for n,b in entries.items():
    info=zipfile.ZipInfo(n);info.create_system=3;info.external_attr=((stat.S_IFLNK|0o777) if n==name else (stat.S_IFREG|0o644))<<16
    z.writestr(info,b)
  reject(lambda:review_archive(zpath))
  def restore(path,fn):
   old=path.read_bytes();path.unlink();fn(path)
   try:
    r=inspect(project,bsp,'doc','doc');assert not r['complete'];reject(lambda:collect(project,bsp,'doc','doc',d/'blocked.zip'))
   finally:
    if path.exists() or path.is_symlink():path.unlink()
    put(path,old)
  restore(project/(QSYS+'.qsys'),lambda x:put(x,b'wrong source'))
  restore(project/(TOP+'.sv'),lambda x:put(x,b'wrong shell'))
  restore(project/'doc.qsf',lambda x:put(x,b'set_global_assignment -name TOP_LEVEL_ENTITY wrong\n'))
  restore(bsp/'generated/pll_config.h',lambda x:None)
  restore(bsp/'generated/pll_config.h',lambda x:put(x,b''))
  restore(bsp/'generated/pll_config.h',lambda x:x.symlink_to(project/'doc.qpf'))
  restore(bsp/'generated/pll_config.h',lambda x: x.write_bytes(b'0'*(MAX_FILE+1)))
  restore(handoff/'sequencer_auto.h',lambda x:None)
  h2=project/'hps_isw_handoff'/'other';h2.mkdir();assert not inspect(project,bsp,'doc','doc')['complete'];h2.rmdir()
  reject(lambda:collect(project,bsp,'doc','doc',ray));assert not inspect(project,bsp,'../doc','doc')['complete']
  reject(lambda:collect(project,bsp,'doc','doc',project/'evidence.zip'))
  (project/'qsys').mkdir();(project/'rtl').mkdir()
  for n in PROJECT_FILES:(project/n).rename(project/('rtl' if n==TOP+'.sv' else 'qsys')/n)
  assert inspect(project,bsp,'doc','doc')['inventory_sha256']==m['inventory_sha256']
  put(project/(QSYS+'.qsys'),(project/'qsys'/(QSYS+'.qsys')).read_bytes());assert not inspect(project,bsp,'doc','doc')['complete']
  if a.actual:
   result=inspect(a.actual,None,'doc','doc');assert not result['complete'];print('ACTUAL prior Qsys generation not BSP-complete:',len(result['missing']),len(result['invalid']))
 print('PASS collector deterministic complete fixture and 23 rejected incomplete/unsafe variants; no BSP/boot proof')
if __name__=='__main__':main()
