#!/usr/bin/env python3
"""Read exact targeted post-fit evidence, never turn tool success into signoff."""
import argparse,json,math,re,tarfile,zipfile
from pathlib import Path,PurePosixPath
from package_atlas_document_v4_timing import NAME
from review_atlas_document_v4_map import require,code
CORNERS=('slow_cold','slow_hot','fast_cold','fast_hot')
REPORTS={'unconstrained','clock_setup','clock_hold'}|{stem+'_'+c for c in CORNERS for stem in ('sys_setup','sys_hold','mtbf','pulse','guard_setup','guard_hold','guard_recovery','guard_removal')}
REQUIRED={'map-gate.json','timing.log','timing.exit-code','postcheck.log','postcheck.exit-code'}
ALLOWED=REQUIRED|{'report_status.tsv','register_inventory.tsv'}|{n+'.rpt' for n in REPORTS}
CHECK=b'PASS: verified matching Map evidence and all source/Qsys hashes\n'
def read_archive(path):
 require(path.is_file() and not path.is_symlink() and path.stat().st_size<=128_000_000,'invalid timing archive')
 out={};total=0
 with tarfile.open(path,'r|gz') as t:
  for idx,m in enumerate(t):
   require(idx<=len(ALLOWED)+1,'too many members');n=PurePosixPath(m.name)
   require(not n.is_absolute() and '..' not in n.parts and not m.issym() and not m.islnk(),'unsafe timing member')
   if m.isdir():require(str(n)=='.','unexpected directory');continue
   require(m.isfile() and len(n.parts)==1 and n.name in ALLOWED and n.name not in out,'unexpected/duplicate member')
   require(0<m.size<=50_000_000,'invalid member size');total+=m.size;require(total<=256_000_000,'expanded report budget')
   f=t.extractfile(m);require(f is not None,'missing member')
   with f:b=f.read(m.size+1)
   require(len(b)==m.size,'truncated timing evidence');out[n.name]=b
 require(REQUIRED<=set(out),'missing required evidence');return out
def path_summary(txt):
 rows=[];headers=None;active=False
 for line in txt.splitlines():
  if not line.startswith(';'):
   if active and rows and not line.startswith('+'):break
   continue
  p=[x.strip() for x in line.split(';')[1:-1]]
  if p[:5]==['Slack','From Node','To Node','Launch Clock','Latch Clock']:headers=p;active=True;continue
  if not active:continue
  if len(p)!=len(headers):
   if rows:break
   continue
  try:slack=float(p[0])
  except ValueError:
   if rows:break
   continue
  require(math.isfinite(slack),'nonfinite slack');rows.append({'slack_ns':slack,'from':p[1],'to':p[2],'launch':p[3],'latch':p[4]});require(len(rows)<=80,'too many paths')
 # Missing summary is never a passed path, particularly async controls.
 if not rows:return {'path_data_available':False,'path_count':0}
 require(all(rows[i]['slack_ns']<=rows[i+1]['slack_ns']+0.001 for i in range(len(rows)-1)),'unordered paths')
 return {'path_data_available':True,'path_count':len(rows),'negative_count':sum(r['slack_ns']<0 for r in rows),'worst_path':rows[0]}
def review(archive,kit):
 rows=read_archive(archive)
 with zipfile.ZipFile(kit) as z:
  names=[n for n in z.namelist() if n in {NAME.replace('R2',suffix)+'/map-gate.json' for suffix in ('R2','R3','R4','R5','R6','R7','R8')}]
  require(len(names)==1,'ambiguous timing profile');raw=z.read(names[0])
 require(raw==rows['map-gate.json'],'timing gate mismatch');gate=json.loads(raw)
 require(gate.get('fit_success') is True and gate.get('timing_reports_available') is True and gate.get('fit_candidate') is True and gate.get('physical_access_allowed') is False,'invalid fitted gate')
 return review_rows(rows,gate)
def review_rows(rows,gate,metadata_postcheck=False):
 rc=code(rows['timing.exit-code']);post=code(rows['postcheck.exit-code']);result={'status':'document_v4_timing_evidence_only','timing_exit_code':rc,'postcheck_exit_code':post,'integrity_ok':post==0 or metadata_postcheck,'reports_complete':False,'physical_access_allowed':False,'timing_exception_allowed':False,'raw_async_loss_width_qualified':False}
 if post and not metadata_postcheck:return result
 if metadata_postcheck:
  require(post==1 and rows['postcheck.log']==b'source/report changed: atlas_document_v4_map.qsf\n','unexpected metadata postcheck case')
  result['independent_postcheck_verified']=True
 else:require(rows['postcheck.log']==CHECK,'postcheck evidence mismatch')
 if 'report_status.tsv' not in rows:
  require(rc!=0,'missing status report');return result
 lines=rows['report_status.tsv'].decode().splitlines();require(lines and lines[0]=='report\tstatus','invalid report status header');state={}
 for line in lines[1:]:
  p=line.split('\t');require(len(p)==2 and p[0] not in state and p[0] in REPORTS|{'guard_registers','continuity_marker_registers'},'unexpected/duplicate status row');state[p[0]]=p[1]
 for n,s in state.items():
  if n in REPORTS:require(s in ('OK','ERROR'),'bad operation status')
  else:require(re.fullmatch(r'0|[1-9][0-9]*',s),'bad endpoint count')
 reports={n:s for n,s in state.items() if n in REPORTS}
 if 'register_inventory.tsv' in rows:
  inv=rows['register_inventory.tsv'].decode().splitlines();require(inv and inv[0]=='register\ttype','inventory format')
  names=[]
  for line in inv[1:]:
   p=line.split('\t');require(len(p)==2 and all(p),'bad fitted register row');names.append(p[0])
  require(len(names)==len(set(names)),'duplicate register name')
  guard=sum('atlas_fpga_continuity_guard' in n for n in names);marker=sum('continuity_ok' in n for n in names)
  require(int(state.get('guard_registers',-1))==guard and int(state.get('continuity_marker_registers',-1))==marker,'fitted inventory count mismatch')
  result.update(register_count=len(names),guard_register_count=guard,continuity_marker_count=marker)
 if rc==0:
  log=rows['timing.log'].decode();require('ATLAS16 TARGETED REPORTS DONE; errors=0' in log,'missing successful completion')
  require(set(reports)==REPORTS and all(s=='OK' for s in reports.values()) and result.get('guard_register_count',0)>0 and result.get('continuity_marker_count',0)>0,'incomplete report status')
  require(all(n+'.rpt' in rows for n in REPORTS),'missing successful report')
  for m in ('slow','fast'):
   for temp in (-40,100):require(f'ATLAS16 CORNER {m} 1100mV {temp}C' in log,'missing corner')
  result['reports_complete']=True
 result['failed_reports']=sorted(n for n,s in reports.items() if s=='ERROR')
 result['missing_reports']=sorted(n for n in REPORTS if n+'.rpt' not in rows)
 result['paths']={n:path_summary(rows[n+'.rpt'].decode()) for n in sorted(REPORTS) if n.startswith(('sys_setup','sys_hold','guard_')) and reports.get(n)=='OK' and n+'.rpt' in rows}
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('kit',type=Path);a=p.parse_args();print(json.dumps(review(a.archive,a.kit),sort_keys=True,indent=2))
