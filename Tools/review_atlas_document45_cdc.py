#!/usr/bin/env python3
"""Read-only exact Document45 post-fit detail review; never a release gate."""
import argparse,json,re,tarfile,zipfile
from pathlib import Path,PurePosixPath
from package_atlas_document45_cdc import NAME
from review_atlas_document45_hid_fit import review as fit_review,returned_rows,kit_rows,sha,REV,OUTPUT
from review_atlas_afsm_fit_evidence import require,exit_code,native45_clock_profile
from review_atlas_afsm_cdc_details import mtbf
from review_atlas_document_v4_timing import path_summary
CORNERS=(('slow',-40,'slow_cold'),('slow',100,'slow_hot'),('fast',-40,'fast_cold'),('fast',100,'fast_hot'))
REPORTS={'unconstrained','clock_setup','clock_hold'}|{s+'_'+c for _,_,c in CORNERS for s in ('mtbf','pulse','sys_setup','sys_hold','sys_recovery','sys_removal','pix_setup','pix_hold','pix_recovery','pix_removal')}
REQUIRED={'gate.json','cdc.log','cdc.exit-code','postcheck.log','postcheck.exit-code'}
ALLOWED=REQUIRED|{'report_status.tsv','register_inventory.tsv'}|{n+'.rpt' for n in REPORTS}
def archive_rows(path):
 require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=128_000_000,'invalid CDC archive')
 rows={};total=0
 with tarfile.open(path,'r|gz') as t:
  for i,m in enumerate(t):
   require(i<=len(ALLOWED)+1,'too many CDC archive members')
   p=PurePosixPath(m.name);require(not p.is_absolute() and '..' not in p.parts and not m.issym() and not m.islnk(),'unsafe CDC member')
   if m.isdir():require(str(p)=='.','unexpected CDC directory');continue
   n=p.as_posix();require(m.isfile() and n in ALLOWED and n not in rows and 0<m.size<=64_000_000,'unexpected or oversize CDC member')
   total+=m.size;require(total<=256_000_000,'expanded CDC budget')
   f=t.extractfile(m);require(f is not None,'missing CDC member')
   with f:b=f.read(m.size+1)
   require(len(b)==m.size,'truncated CDC member');rows[n]=b
 require(REQUIRED<=set(rows),'missing CDC evidence');return rows
def review(fit_evidence,fit_kit,cdc_evidence,cdc_kit,postcheck=None):
 fit=fit_review(fit_evidence,fit_kit);prior=returned_rows(fit_evidence);_,manifest=kit_rows(fit_kit)
 require(all(fit.get(k) is True for k in ('integrity_ok','fit_success','structural_retention_ok','hid_structure_observed','pins_match','clock_periods_match','timing_reports_available','timing_complete')),'ineligible prior fit')
 rows=archive_rows(cdc_evidence)
 with zipfile.ZipFile(cdc_kit) as z:
  n=NAME+'/gate.json';require(z.namelist().count(n)==1 and z.getinfo(n).file_size<100000,'invalid diagnostic kit gate')
  require(z.read(n)==rows['gate.json'],'CDC gate mismatch')
 g=json.loads(rows['gate.json']);files=dict(manifest);files.update({n:sha(b) for n,b in prior.items()})
 ok,clk=native45_clock_profile(prior[OUTPUT+'/'+REV+'.sta.rpt'].decode())
 require(ok and g['status']=='exact_document45_cdc_diagnostic_only' and g['revision']==REV and g['physical_access_allowed'] is False and g['system_clock']==clk[0] and g['pixel_clock']==clk[1] and g['files']==files and g['fit_candidate']==fit['fit_candidate'] and g['fit_evidence_sha256']==sha(fit_evidence.read_bytes()) and g['source_kit_sha256']==sha(fit_kit.read_bytes()),'wrong CDC evidence binding')
 rc=exit_code(rows['cdc.exit-code']);post=exit_code(rows['postcheck.exit-code'])
 result=dict(status='document45_cdc_review_only',cdc_exit_code=rc,postcheck_exit_code=post,integrity_ok=post==0,
             reports_complete=False,physical_access_allowed=False,boot_qualified=False,timing_exception_allowed=False,
             raw_async_loss_width_qualified=False,prior_fit_candidate=fit['fit_candidate'])
 if post:
  if postcheck is None:return result
  from package_atlas_document45_cdc_postcheck import verify_postcheck
  require(verify_postcheck(fit_evidence,fit_kit,cdc_evidence,cdc_kit,*postcheck),'independent postcheck failed')
  result['integrity_ok']=True;result['independent_metadata_postcheck_verified']=True
 else:
  require(postcheck is None and rows['postcheck.log']==f'PASS exact reviewed sources and Fit evidence {len(files)}\n'.encode(),'postcheck log mismatch')
 if 'report_status.tsv' not in rows:
  require(rc!=0,'missing CDC status');return result
 lines=rows['report_status.tsv'].decode().splitlines();require(lines and lines[0]=='report\tstatus','invalid status header')
 statuses={}
 for line in lines[1:]:
  p=line.split('\t');require(len(p)==2 and p[0] in REPORTS and p[0] not in statuses and p[1] in ('OK','ERROR'),'unexpected/duplicate report status');statuses[p[0]]=p[1]
 result['failed_reports']=sorted(n for n,s in statuses.items() if s=='ERROR')
 result['missing_reports']=sorted(n for n in REPORTS if n+'.rpt' not in rows)
 if rc:return result
 require(set(statuses)==REPORTS and all(s=='OK' for s in statuses.values()) and not result['missing_reports'],'incomplete successful CDC result')
 require('register_inventory.tsv' in rows,'missing fitted register inventory')
 log=rows['cdc.log'].decode()
 require('ATLAS16 DOCUMENT45 CDC REPORTS DONE; errors=0' in log and 'Timing Analyzer was successful. 0 errors' in log,'missing CDC completion')
 for model,temp,_ in CORNERS:require(f'ATLAS16 CORNER {model} 1100mV {temp}C' in log,'missing corner')
 inv=rows['register_inventory.tsv'].decode().splitlines();require(inv and inv[0]=='register\ttype','inventory format')
 names=set()
 for line in inv[1:]:
  p=line.split('\t');require(len(p)==2 and all(p) and p[0] not in names,'duplicate or bad register');names.add(p[0])
 require(names and f'ATLAS16 REGISTER INVENTORY {len(names)}' in log,'register count mismatch')
 summary={}
 for l in rows['unconstrained.rpt'].decode().splitlines():
  p=[x.strip() for x in l.split(';')[1:-1]] if l.startswith(';') else []
  if len(p)==3 and p[0] in fit['unconstrained_summary']:
   require(p[0] not in summary and all(re.fullmatch(r'[0-9,]+',v) for v in p[1:]),'duplicate or bad UCP summary')
   summary[p[0]]=dict(setup=int(p[1].replace(',','')),hold=int(p[2].replace(',','')))
 require(summary==fit['unconstrained_summary'],'unconstrained summary differs from fit')
 require('Setup Transfers' in rows['clock_setup.rpt'].decode() and 'Hold Transfers' in rows['clock_hold.rpt'].decode(),'missing clock transfer table')
 corner={}
 for _,_,c in CORNERS:
  try:chains=mtbf(rows['mtbf_'+c+'.rpt'].decode())
  except (ValueError,KeyError,IndexError,TypeError) as e:raise ValueError('invalid MTBF report '+c) from e
  for chain in chains['chains']:require(all(n in names for n in chain['registers']),'MTBF chain missing fitted member')
  corner[c]=chains
 paths={n:path_summary(rows[n+'.rpt'].decode()) for n in REPORTS if n.startswith(('sys_','pix_'))}
 result.update(reports_complete=True,register_count=len(names),unconstrained_summary=summary,mtbf=corner,paths=paths)
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('fit_evidence','fit_kit','cdc_evidence','cdc_kit'):p.add_argument(n,type=Path)
 p.add_argument('--postcheck',nargs=3,type=Path,metavar=('OBSERVED_QSF','POSTCHECK_KIT','POSTCHECK_JSON'));a=p.parse_args();print(json.dumps(review(a.fit_evidence,a.fit_kit,a.cdc_evidence,a.cdc_kit,a.postcheck),sort_keys=True,indent=2))
