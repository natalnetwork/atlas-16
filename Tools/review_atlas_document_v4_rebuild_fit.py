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

def review(archive,rebuild_kit):
 require(archive.is_file() and not archive.is_symlink() and archive.stat().st_size<=168_000_000,'invalid combined archive')
 require(rebuild_kit.is_file() and not rebuild_kit.is_symlink() and rebuild_kit.stat().st_size<=4_000_000,'invalid combined source kit')
 with zipfile.ZipFile(rebuild_kit) as z:
  name=NAME+'/source-map-r2.zip';require(z.namelist().count(name)==1 and z.getinfo(name).file_size<4_000_000,'invalid embedded source kit');kit=z.read(name)
 with tempfile.TemporaryDirectory() as td:
  root=Path(td);map_kit=root/'map.zip';map_kit.write_bytes(kit);paths={}
  with tarfile.open(archive,'r|gz') as t:
   for idx,m in enumerate(t):
    require(idx<5,'too many combined archive members');n=PurePosixPath(m.name).as_posix()
    require(m.isfile() and n in ('gate.log',MAP,FIT) and n not in paths and not m.issym() and not m.islnk(),'unexpected combined archive member')
    limit=128_000_000 if n==FIT else 32_000_000 if n==MAP else 500_000
    require(0<m.size<=limit,'combined member size');f=t.extractfile(m);require(f is not None,'missing combined member')
    dst=root/Path(n).name
    with f,dst.open('xb') as out:
     remaining=m.size
     while remaining:
      b=f.read(min(remaining,1024*1024));require(b,'truncated combined member');out.write(b);remaining-=len(b)
    paths[n]=dst
  require('gate.log' in paths,'missing combined gate log')
  if MAP not in paths:
   require(FIT not in paths,'Fit without Map');return {'status':'no_map_report','physical_access_allowed':False,'boot_qualified':False}
  gate=map_review(paths[MAP],map_kit);out={'status':'combined_map_review','map':gate,'physical_access_allowed':False,'boot_qualified':False}
  if FIT in paths:
   require(gate['fit_candidate'],'Fit despite failed structural gate');fit_kit=root/'fit.zip'
   with contextlib.redirect_stdout(io.StringIO()):package(paths[MAP],map_kit,fit_kit)
   out.update(status='combined_fit_review',fit=fit_review(paths[FIT],fit_kit))
  return out
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('kit',type=Path);a=p.parse_args();print(json.dumps(review(a.archive,a.kit),indent=2,sort_keys=True))
