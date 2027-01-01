#!/usr/bin/env python3
"""Independent R7 canonical detail gate. Never authorizes physical access."""
import argparse,collections,csv,io,json,math,re,tarfile,zipfile
from pathlib import Path,PurePosixPath
from review_atlas_afsm_fit_evidence import require,exit_code,native45_clock_profile
from review_atlas_document45_hid_fit import review as fit_review,returned_rows,kit_rows,sha,REV,OUTPUT
from package_atlas_document45_r7_coverage import NAME,BASE,canonical_qsf_hashes,identity
CORNERS=('slow_cold','slow_hot','fast_cold','fast_hot')
RESET_NAMES=tuple(f'{p}[{i}]' for p in ('atlas16_top:core|external_720p.reset_pipe','atlas_native720_hdmi_out:native_output.output_bank|pixel_reset_pipe') for i in (0,1))
BASE_REPORTS={'unconstrained','clock_setup','clock_hold'}|{s+'_'+c for c in CORNERS for s in ('mtbf','pulse','sys_setup','sys_hold','sys_recovery','sys_removal','pix_setup','pix_hold','pix_recovery','pix_removal')}
REPORTS=BASE_REPORTS|{'exceptions_setup','exceptions_hold','actual_sdc','ignored_sdc','clocks'}|{f'control_{i}_{k}_exceptions' for i in range(26) for k in ('setup','hold')}|{f'bundle_{i}_{k}_exceptions' for i in range(9) for k in ('setup','hold')}|{f'{s}_{c}' for s in ('same_sys','same_pix','max_skew') for c in CORNERS}|{f'bundle_{i}_{k}_{c}' for i in range(9) for k in ('setup','hold') for c in CORNERS}
OTHER={'gate.json','cdc.log','cdc.exit-code','postcheck.log','postcheck.exit-code','report_status.tsv','register_inventory.tsv','constraint_endpoints.tsv','buffer_paths.tsv','reset_pins.tsv','reset_path_pairs.tsv'}
assert len(REPORTS)==202
def report_summary(text):
 m=re.search(r'Report (?:Timing|Max Skew): Found (\d+)(?: \w+)? paths \((\d+) violated\)\.\s*Worst case slack is\s*([-+]?\d+(?:\.\d+)?)',text)
 if not m:return dict(ok=False,count=0,violations=None,slack=None)
 n,bad,slack=int(m[1]),int(m[2]),float(m[3])
 return dict(ok=n>0 and bad==0 and slack>=0,count=n,violations=bad,slack=slack)
def reset_pair_review(rows):
 groups=collections.defaultdict(list)
 expected={(c,n,d,k) for c in CORNERS for n in RESET_NAMES for d in ('sys','pix') for k in ('setup','hold','recovery','removal')}|{(c,'local','pix',k) for c in CORNERS for k in ('recovery','removal')}
 for r in rows:
  key=tuple(r[x] for x in ('corner','register','domain','kind'))
  require(key in expected,'unexpected reset report group')
  groups[key].append(r)
 require(set(groups)==expected,'incomplete reset pair inventory')
 failed=[];mins={};removal_pairs=0
 for key,group in groups.items():
  corner,name,domain,kind=key;counts={int(r['count']) for r in group}
  require(len(counts)==1 and min(counts)>=0,'inconsistent reset pair count')
  n=counts.pop()
  if n==0:require(len(group)==1 and all(group[0][a]=='-' for a in ('slack','from','to')),'invalid empty reset group')
  else:
   require(n==len(group) and len({(r['from'],r['to']) for r in group})==n,'duplicate or missing reset pair')
   slacks=[float(r['slack']) for r in group];require(all(math.isfinite(x) for x in slacks),'invalid slack')
   mins[key]=min(slacks)
   if min(slacks)<0:failed.append(key)
  if domain=='sys':
   if kind!='removal' and n!=0:failed.append(key)
   if kind=='removal':
    removal_pairs+=n
    if n==0:failed.append(key)
  if domain=='pix' and ((name=='local') or (name.endswith('[1]') and kind in ('setup','hold'))) and n==0:failed.append(key)
 return dict(scope_pass=not failed,failed=[list(k) for k in sorted(set(failed))],system_removal_pairs=removal_pairs,
             minimum_system_removal_ns=min((v for k,v in mins.items() if k[2:] == ('sys','removal')),default=None),
             minimum_local_stage_ns=min((v for k,v in mins.items() if k[2]=='pix' and k[1]!='local' and k[3] in ('setup','hold')),default=None))
def archive(p):
 require(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=128_000_000,'detail archive size')
 result={};total=0;allowed=OTHER|{n+'.rpt' for n in REPORTS}
 with tarfile.open(p,'r|gz') as t:
  for i,m in enumerate(t):
   require(i<=len(allowed)+1,'too many members')
   n=PurePosixPath(m.name);require(not n.is_absolute() and '..' not in n.parts and not m.issym() and not m.islnk(),'unsafe member')
   if m.isdir():require(str(n)=='.','unexpected directory');continue
   k=n.as_posix();require(m.isfile() and k in allowed and k not in result and 0<m.size<=64_000_000,'invalid member')
   total+=m.size;require(total<=256_000_000,'expanded details too large')
   with t.extractfile(m) as f:b=f.read(m.size+1)
   require(len(b)==m.size,'truncated evidence');result[k]=b
 return result
def tsv(b,fields):
 r=csv.DictReader(io.StringIO(b.decode()),delimiter='\t')
 require(r.fieldnames==fields,'unexpected TSV schema')
 rows=list(r);require(all(None not in row and None not in row.values() for row in rows),'bad TSV row');return rows
def review(fit,kit,details,detailkit,*,variant='r7'):
 name,_,_,base=identity(variant)
 require(sha(kit.read_bytes())==base,'wrong exact timing kit')
 f=fit_review(fit,kit);prior=returned_rows(fit);original,manifest=kit_rows(kit)
 require(all(f.get(k) is True for k in ('integrity_ok','fit_success','structural_retention_ok','hid_structure_observed','pins_match','clock_periods_match','timing_complete')),'ineligible fit')
 a=archive(details);require(OTHER<=set(a),'incomplete detail metadata')
 with zipfile.ZipFile(detailkit) as z:
  n=name+'/gate.json';require(z.namelist().count(n)==1 and z.getinfo(n).file_size<100000 and z.read(n)==a['gate.json'],'detail gate mismatch')
 g=json.loads(a['gate.json']);files=dict(manifest);files.update({n:sha(b) for n,b in prior.items()})
 ok,clk=native45_clock_profile(prior[OUTPUT+'/'+REV+'.sta.rpt'].decode())
 require(ok and g['status']==f'exact_{variant}_coverage_diagnostic_only' and g['revision']==REV and not g['physical_access_allowed'] and g['source_kit_sha256']==base and g['fit_evidence_sha256']==sha(fit.read_bytes()) and g['files']==files and g['qsf_accepted_sha256']==canonical_qsf_hashes(original[REV+'.qsf']) and [g['system_clock'],g['pixel_clock']]==list(clk),'incorrect detail identity')
 require(exit_code(a['cdc.exit-code'])==0 and exit_code(a['postcheck.exit-code'])==0,'detail/postcheck failed')
 status=tsv(a['report_status.tsv'],['report','status']);require(len(status)==202 and {r['report'] for r in status}==REPORTS and all(r['status']=='OK' for r in status),'incomplete report coverage')
 require({n+'.rpt' for n in REPORTS}<=set(a),'missing reports')
 log=a['cdc.log'].decode();require('ATLAS16 CLOCK PROOF deferred=0' in log and 'ATLAS16 DOCUMENT45 CDC REPORTS DONE; errors=0' in log,'strict clock proof absent')
 pins=tsv(a['reset_pins.tsv'],['register','pin','source_clock','kind'])
 require(len(pins)==4 and {p['register'] for p in pins}==set(RESET_NAMES) and len({p['pin'] for p in pins})==4 and all(p['pin'].endswith('|clrn') and p['source_clock']==clk[0] and p['kind']=='setup_only' for p in pins),'incorrect pin inventory')
 resets=reset_pair_review(tsv(a['reset_path_pairs.tsv'],['corner','register','domain','kind','count','slack','from','to']))
 names={f'same_{d}_{c}' for d in ('sys','pix') for c in CORNERS}|{f'max_skew_{c}' for c in CORNERS}|{f'bundle_{i}_{k}_{c}' for i in range(9) for k in ('setup','hold') for c in CORNERS}
 metrics={n:report_summary(a[n+'.rpt'].decode()) for n in sorted(names)}
 failures=[n for n,v in metrics.items() if not v['ok'] or (n.startswith('max_skew_') and v['count']!=18)]
 # Scope closure only: unresolved I/O, vendor constraints, MTBF and
 # device provider/boot/real acceptance remain independently mandatory.
 return dict(status=f'{variant}_audited_timing_scope_only',reports_complete=True,reset_scope=resets,failed_reports=failures,
     audited_timing_scope_pass=f['reported_timing_nonnegative'] and f['hps_negative_margin_count']==0 and resets['scope_pass'] and not failures,
     unconstrained_summary=f['unconstrained_summary'],vendor_ignored_review_required=True,mtbf_review_required=True,
     provider_qualified=False,boot_qualified=False,physical_access_allowed=False,metrics=metrics)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('fit','kit','details','detailkit'):p.add_argument(n,type=Path)
 p.add_argument('--variant',choices=['r7','r8'],default='r7');a=p.parse_args();print(json.dumps(review(a.fit,a.kit,a.details,a.detailkit,variant=a.variant),sort_keys=True,indent=2))
