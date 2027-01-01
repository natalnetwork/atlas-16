#!/usr/bin/env python3
"""Read-only actual document v4 R2 Fitter/STA review. No hardware approval."""
import argparse,hashlib,json,re,tarfile,zipfile
from pathlib import Path,PurePosixPath
from package_atlas_document_v4_fit import NAME
from package_atlas_document_v4_map import REV,TOP,OUTDIR
from review_atlas_document_v4_map import require,sha,code
from review_atlas_afsm_fit_evidence import review_rows
REQUIRED={'SOURCE-SHA256SUMS','QSYS-SHA256SUMS','map-gate.json','fit.log','fit.exit-code','sta.log','sta.exit-code',
 'fit-precheck.log','fit-postcheck.log','fit-postcheck.exit-code','sta-postcheck.log','sta-postcheck.exit-code',REV+'.map.summary',REV+'.map.rpt'}
ALLOWED=REQUIRED|{REV+'.'+n for n in ('fit.summary','fit.rpt','sta.summary','sta.rpt','pin')}|{'hps_sdram_p0_summary.csv'}
CHECK=b'PASS: verified matching Map evidence and all source/Qsys hashes\n'
def archive_rows(path):
 require(path.is_file() and not path.is_symlink() and path.stat().st_size<=128_000_000,'invalid fit archive')
 rows={};total=0
 with tarfile.open(path,'r|gz') as t:
  for i,m in enumerate(t):
   require(i<30,'excessive archive members');n=PurePosixPath(m.name)
   require(not n.is_absolute() and '..' not in n.parts and not m.issym() and not m.islnk(),'unsafe archive member')
   if m.isdir():require(str(n)=='.','unexpected directory');continue
   require(m.isfile() and len(n.parts)==1 and n.name in ALLOWED and n.name not in rows,'unexpected/duplicate member')
   require(0<m.size<=120_000_000,'invalid member size');total+=m.size
   require(total<=256_000_000,'expanded report budget exceeded');f=t.extractfile(m);require(f is not None,'missing member')
   with f:b=f.read(m.size+1)
   require(len(b)==m.size,'truncated report');rows[n.name]=b
 require(REQUIRED<=set(rows),'missing required evidence');return rows
def review(archive,kit,fit_name=NAME):
 rows=archive_rows(archive)
 require(kit.is_file() and not kit.is_symlink() and kit.stat().st_size<=1_000_000,'invalid kit')
 with zipfile.ZipFile(kit) as z:
  name=fit_name+'/map-gate.json';require(z.namelist().count(name)==1 and z.getinfo(name).file_size<100_000,'ambiguous map gate');raw=z.read(name)
 require(raw==rows['map-gate.json'],'gate changed');gate=json.loads(raw)
 require(gate.get('fit_candidate') is True and gate.get('structural_retention_ok') is True and gate.get('map_success') is True and gate.get('physical_access_allowed') is False and gate.get('revision')==REV,'wrong retained map gate')
 for n in ('SOURCE-SHA256SUMS','QSYS-SHA256SUMS',REV+'.map.summary',REV+'.map.rpt'):
  p=OUTDIR+'/'+n if n.startswith(REV+'.') else n
  require(sha(rows[n])==gate['local_evidence_sha256'][p],'input evidence changed '+n)
 require(rows['fit-precheck.log']==CHECK,'precheck evidence missing')
 fc=code(rows['fit.exit-code']);fcheck=code(rows['fit-postcheck.exit-code'])
 ran=rows['sta.exit-code'].strip()!=b'not-run'
 require(ran==(fc==0 and fcheck==0),'incorrect STA sequencing')
 if not fcheck:require(rows['fit-postcheck.log']==CHECK,'post-Fit check mismatch')
 if not ran:
  require(rows['sta-postcheck.exit-code'].strip()==b'not-run' and rows['sta-postcheck.log']==b'Not run.\n','unexpected STA postcheck')
  require(not any(n.startswith(REV+'.sta.') for n in rows),'unexpected STA report')
  scheck=None
 else:
  scheck=code(rows['sta-postcheck.exit-code']);code(rows['sta.exit-code'])
  if not scheck:require(rows['sta-postcheck.log']==CHECK,'post-STA check mismatch')
 if fcheck or scheck:
  return {'status':'document_v4_fit_integrity_failure','integrity_ok':False,'fit_candidate':False,'fit_exit_code':fc,'fit_postcheck_exit_code':fcheck,'sta_postcheck_exit_code':scheck,'physical_access_allowed':False,'boot_qualified':False}
 result=review_rows(rows,gate,rev=REV,top=TOP,outdir=OUTDIR)
 # This does not close paths omitted from the SDC, prove CDC, or qualify boot.
 # No timing/physical green light even when vendor summary rows are clean.
 result.update(status='document_v4_fit_evidence_only',integrity_ok=True,fit_candidate=bool(result['fit_success']),boot_qualified=False,physical_access_allowed=False)
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('kit',type=Path);a=p.parse_args();print(json.dumps(review(a.archive,a.kit),sort_keys=True,indent=2))
