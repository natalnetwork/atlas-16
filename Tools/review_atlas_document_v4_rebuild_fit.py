#!/usr/bin/env python3
"""Review a combined fresh R2 Map and separately gated Fit/STA return.
Only bounded original evidence archives are read; nothing is executed.
"""
import argparse,contextlib,io,json,tarfile,tempfile,zipfile
from pathlib import Path,PurePosixPath
from package_atlas_document_v4_rebuild_fit import NAME,MAP_RESULT,FIT_RESULT,NAME_R2
from package_atlas_document_v4_fit import package
from review_atlas_document_v4_map import review as map_review,require
from review_atlas_document_v4_fit import review as fit_review
MAP=NAME_R2+'/'+MAP_RESULT;FIT=NAME_R2+'/'+FIT_RESULT

def review(archive,rebuild_kit,profile=NAME_R2):
 if profile not in (NAME_R2,NAME_R2.replace('R2','R3')):raise ValueError('unknown Map profile')
 r3=profile!=NAME_R2;outer_name=NAME.replace('R2','R3') if r3 else NAME
 map_member=profile+'/'+MAP_RESULT.replace('R2','R3') if r3 else MAP
 fit_member=profile+'/'+FIT_RESULT.replace('R2','R3') if r3 else FIT
 fit_name='Atlas16-Document-v4-Fit-R3' if r3 else 'Atlas16-Document-v4-Fit-R2'
 require(archive.is_file() and not archive.is_symlink() and archive.stat().st_size<=168_000_000,'invalid combined archive')
 require(rebuild_kit.is_file() and not rebuild_kit.is_symlink() and rebuild_kit.stat().st_size<=4_000_000,'invalid combined source kit')
 with zipfile.ZipFile(rebuild_kit) as z:
  name=outer_name+('/source-map-r3.zip' if r3 else '/source-map-r2.zip');require(z.namelist().count(name)==1 and z.getinfo(name).file_size<4_000_000,'invalid embedded source kit');kit=z.read(name)
 with tempfile.TemporaryDirectory() as td:
  root=Path(td);map_kit=root/'map.zip';map_kit.write_bytes(kit);paths={}
  with tarfile.open(archive,'r|gz') as t:
   for idx,m in enumerate(t):
    require(idx<5,'too many combined archive members');n=PurePosixPath(m.name).as_posix()
    require(m.isfile() and n in ('gate.log',map_member,fit_member) and n not in paths and not m.issym() and not m.islnk(),'unexpected combined archive member')
    limit=128_000_000 if n==fit_member else 32_000_000 if n==map_member else 500_000
    require(0<m.size<=limit,'combined member size');f=t.extractfile(m);require(f is not None,'missing combined member')
    dst=root/Path(n).name
    with f,dst.open('xb') as out:
     remaining=m.size
     while remaining:
      b=f.read(min(remaining,1024*1024));require(b,'truncated combined member');out.write(b);remaining-=len(b)
    paths[n]=dst
  require('gate.log' in paths,'missing combined gate log')
  if map_member not in paths:
   require(fit_member not in paths,'Fit without Map');return {'status':'no_map_report','physical_access_allowed':False,'boot_qualified':False}
  gate=map_review(paths[map_member],map_kit);out={'status':'combined_map_review','map':gate,'physical_access_allowed':False,'boot_qualified':False}
  if fit_member in paths:
   require(gate['fit_candidate'],'Fit despite failed structural gate');fit_kit=root/'fit.zip'
   with contextlib.redirect_stdout(io.StringIO()):package(paths[map_member],map_kit,fit_kit,profile=profile)
   out.update(status='combined_fit_review',fit=fit_review(paths[fit_member],fit_kit,fit_name=fit_name))
  return out
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('kit',type=Path);p.add_argument('--r3',action='store_true');a=p.parse_args();print(json.dumps(review(a.archive,a.kit,NAME_R2.replace('R2','R3') if a.r3 else NAME_R2),indent=2,sort_keys=True))
