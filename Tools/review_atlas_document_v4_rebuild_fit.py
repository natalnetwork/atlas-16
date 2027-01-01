#!/usr/bin/env python3
"""Review a combined fresh R2 Map and separately gated Fit/STA return.
Only bounded original evidence archives are read; nothing is executed.
"""
import argparse,contextlib,io,json,re,tarfile,tempfile,zipfile
from pathlib import Path,PurePosixPath
from package_atlas_document_v4_rebuild_fit import NAME,MAP_RESULT,FIT_RESULT,NAME_R2
from package_atlas_document_v4_fit import package
from review_atlas_document_v4_map import review as map_review,require
from review_atlas_document_v4_fit import review as fit_review,archive_rows
MAP=NAME_R2+'/'+MAP_RESULT;FIT=NAME_R2+'/'+FIT_RESULT

def require_seed(fit_report,expected):
 rows=re.findall(rb'; Fitter Initial Placement Seed\s*;\s*(\d+)\s*;',fit_report)
 require(len(rows)==1 and int(rows[0])==expected,'unexpected/missing actual Fitter placement seed')
 return expected

def review(archive,rebuild_kit,profile=NAME_R2):
 suffix={NAME_R2:'R2',NAME_R2.replace('R2','R3'):'R3',NAME_R2.replace('R2','R4'):'R4',NAME_R2.replace('R2','R5'):'R5',NAME_R2.replace('R2','R6'):'R6',NAME_R2.replace('R2','R7'):'R7',NAME_R2.replace('R2','R8'):'R8'}.get(profile)
 if suffix is None:raise ValueError('unknown Map profile')
 outer_name=NAME.replace('R2',suffix)
 map_member=profile+'/'+MAP_RESULT.replace('R2',suffix)
 fit_member=profile+'/'+FIT_RESULT.replace('R2',suffix)
 fit_name='Atlas16-Document-v4-Fit-'+suffix
 require(archive.is_file() and not archive.is_symlink() and archive.stat().st_size<=168_000_000,'invalid combined archive')
 require(rebuild_kit.is_file() and not rebuild_kit.is_symlink() and rebuild_kit.stat().st_size<=4_000_000,'invalid combined source kit')
 with zipfile.ZipFile(rebuild_kit) as z:
  name=outer_name+'/source-map-'+suffix.lower()+'.zip';require(z.namelist().count(name)==1 and z.getinfo(name).file_size<4_000_000,'invalid embedded source kit');kit=z.read(name)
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
   if suffix in ('R4','R5','R6','R7','R8') and out['fit']['fit_success']:
    expected_seed=2 if suffix=='R4' else 3
    if suffix in ('R6','R7','R8'):
     with zipfile.ZipFile(io.BytesIO(kit)) as z:meta=json.loads(z.read(profile+'/map-review.json'))
     require(meta.get('key_reset_qualified') is True and meta.get('placement_seed') in ((2,3) if suffix=='R6' else (3,) if suffix=='R7' else (2,)),'invalid qualified reset/seed metadata');expected_seed=meta['placement_seed']
     if suffix=='R8':require(meta.get('sector_store_isolated') is True,'missing isolated sector-store profile')
    rows=archive_rows(paths[fit_member]);out['fit']['placement_seed']=require_seed(rows['atlas_document_v4_map.fit.rpt'],expected_seed)
  return out
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('kit',type=Path);g=p.add_mutually_exclusive_group();g.add_argument('--r3',action='store_true');g.add_argument('--r4',action='store_true');g.add_argument('--r5',action='store_true');g.add_argument('--r6',action='store_true');g.add_argument('--r7',action='store_true');g.add_argument('--r8',action='store_true');a=p.parse_args();print(json.dumps(review(a.archive,a.kit,NAME_R2.replace('R2','R8' if a.r8 else 'R7' if a.r7 else 'R6' if a.r6 else 'R5' if a.r5 else 'R4' if a.r4 else 'R3' if a.r3 else 'R2')),indent=2,sort_keys=True))
