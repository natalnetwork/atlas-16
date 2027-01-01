#!/usr/bin/env python3
"""Independent R9 timing gate over actual archived board-free reports."""
import argparse,collections,hashlib,json,re,tarfile
from pathlib import Path,PurePosixPath
from review_atlas_afsm_fit_evidence import require
from review_atlas_document45_r7_coverage import REPORTS,CORNERS,report_summary,reset_pair_review,tsv
from atlas_document45_r8_scope import scope,normal
GP='atlas_gp_witness:gp_witness|'
HARD='atlas_file_document_hps:hps_sys|atlas_file_document_hps_hps_0:hps_0|atlas_file_document_hps_hps_0_fpga_interfaces:fpga_interfaces|h2f_gp~FF_'
PAIRS={(GP+f'snapshot[{i}]',HARD+str(206-i)) for i in range(23)}|{(GP+'ack',HARD+'183')}|{(GP+'valid',HARD+str(i)) for i in (175,177,179,182)}
assert len(PAIRS)==28
GP_CORNERS=('slow_-40','slow_100','fast_-40','fast_100')
def read_archive(p):
 require(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=64_000_000,'wrong evidence archive');out={};total=0
 with tarfile.open(p,'r|gz') as a:
  for m in a:
   path=PurePosixPath(m.name);require(not path.is_absolute() and '..' not in path.parts and (m.isfile() or m.isdir()),'unsafe archive entry')
   if m.isfile():
    require(m.name not in out and m.size<=64_000_000,'duplicate/oversize report');total+=m.size;require(total<=384_000_000,'expanded evidence too large');out[m.name]=a.extractfile(m).read()
 return out
def path_report(s):
 h=re.search(r'Report Path: Found (\d+) paths\. Longest delay is ([0-9.]+)',s);require(h,'missing path report summary');rows=[]
 for l in s.split('Path #1')[0].splitlines():
  if re.match(r';\s*\d+\.\d+\s*;',l):d,a,b=(x.strip() for x in l.split(';')[1:4]);rows.append((float(d),a,b))
 require(len(rows)==int(h[1]) and len({(a,b) for _,a,b in rows})==len(rows) and max(x[0] for x in rows)==float(h[2]),'incomplete path detail');return rows
def gp_timing(a):
 maxima=[];gp={};passes=True
 for c in GP_CORNERS:
  req=path_report(a[f'r9-gp-paths/{c}_request.rpt'].decode());rsp=path_report(a[f'r9-gp-paths/{c}_response.rpt'].decode());require({(u,v) for _,u,v in req}=={(HARD+'2131',GP+'req_meta')} and {(u,v) for _,u,v in rsp}==PAIRS,'GP physical endpoint mapping mismatch')
  st=report_summary(a[f'r9-gp-paths/{c}_sync_setup.rpt'].decode());ho=report_summary(a[f'r9-gp-paths/{c}_sync_hold.rpt'].decode());s=a[f'r9-gp-paths/{c}_mtbf.rpt'].decode();needle='; Synchronization Node    ; '+GP+'req_meta';idx=s.find(needle);require(idx>=0,'GP MTBF chain absent');seg=s[idx:idx+12000].split('Synchronizer Chain #')[0];
  mtbf='Greater than 1 Billion' in seg and 'User Specified' in seg and re.search(r'Number of Synchronization Registers in Chain\s*;\s*2\s*;',seg) is not None and GP+'req_sync' in seg and HARD+'2131' in seg
  response=max(v for v,_,_ in rsp);maxima.append(response);ok=st['ok'] and st['count']==1 and ho['ok'] and ho['count']==1 and mtbf and response<22.222*4;passes &= ok;gp[c]={'response_ns':response,'request_ns':req[0][0],'setup_ns':st['slack'],'hold_ns':ho['slack'],'two_stage_mtbf':bool(mtbf),'pass':bool(ok)}
 return dict(gp_pass=bool(passes),gp_max_response_ns=max(maxima),gp_models=gp)
def review(p,coverage):
 allrows=read_archive(p);a={k[len(coverage)+1:]:v for k,v in allrows.items() if k.startswith(coverage+'/')};status=tsv(a['report_status.tsv'],['report','status']);require(len(status)==202 and {r['report'] for r in status}==REPORTS and all(r['status']=='OK' for r in status),'incomplete R8-derived report inventory');require({r+'.rpt' for r in REPORTS}<=set(a),'missing report payload')
 require('ATLAS16 CLOCK PROOF deferred=0' in a['cdc.log'].decode() and 'ATLAS16 DOCUMENT45 CDC REPORTS DONE; errors=0' in a['cdc.log'].decode(),'strict clock proof failed');reset=reset_pair_review(tsv(a['reset_path_pairs.tsv'],['corner','register','domain','kind','count','slack','from','to']));raw,logical,bundle=scope(a)
 names={f'same_{d}_{c}' for d in ('sys','pix') for c in CORNERS}|{f'max_skew_{c}' for c in CORNERS}|{f'bundle_{i}_{k}_{c}' for i in range(9) for k in ('setup','hold') for c in CORNERS};metrics={n:report_summary(a[n+'.rpt'].decode()) for n in sorted(names)};failed=[n for n,m in metrics.items() if not m['ok'] or (n.startswith('max_skew_') and m['count']!=18)]
 summary=allrows['output_files_DOCUMENT45_HID/atlas_document45_hid.sta.summary'].decode();slacks=[float(v) for v in re.findall(r'^Slack :\s*(-?\d+\.\d+)',summary,re.M)];require(slacks and all(c in summary for c in ('Slow 1100mV -40C Model','Slow 1100mV 100C Model','Fast 1100mV -40C Model','Fast 1100mV 100C Model')),'missing timing corners');normal_pass=min(slacks)>=0;oldpass=not failed and reset['scope_pass'] and normal_pass;gp=gp_timing(allrows)
 return dict(status='r9_file_only_timing_review',timing_pass=bool(oldpass and gp['gp_pass']),old_scope_pass=bool(oldpass),regular_timing_pass=normal_pass,failed_reports=failed,max_skew_ns={c:metrics['max_skew_'+c]['slack'] for c in CORNERS},reset_logical_pairs=len(logical),bundle_logical_endpoints=len(bundle),reset_physical_pairs=raw,physical_access_allowed=False,provider_qualified=False,**gp)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('evidence',type=Path);p.add_argument('coverage_prefix');a=p.parse_args();print(json.dumps(review(a.evidence,a.coverage_prefix),indent=2,sort_keys=True))
