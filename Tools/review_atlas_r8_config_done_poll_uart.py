#!/usr/bin/env python3
"""Require the independently logged completion phases as well as base isolation."""
import argparse,json,re
from pathlib import Path
from review_atlas_r8_first_config_uart import review as first_review,G
PHASE=re.compile(r'Atlas16 isolated completion phase=(data_written|conf_done_failed|dclk|user_mode) rc=(-?\d+) stat=([0-9a-f]{8}) ctl=([0-9a-f]{8}) mon=([0-9a-f]{8}) dclkstat=([0-9a-f]{8})')
DONE=re.compile(r'Atlas16 isolated completion phase=conf_done rc=(-?\d+) mon=([0-9a-f]{8}) samples=(\d+)')
def review(raw):
 result=first_review(raw);issues=list(result['issues']);lines=[re.sub(r'^\[\s*\d+\.\d+\]\s*','',l.strip()) for l in raw.replace('\r\n','\n').replace('\r','\n').splitlines()];ph=[];idx=[];guard=[]
 for i,line in enumerate(lines):
  if G.fullmatch(line):guard.append(i)
  if line.startswith('Atlas16 isolated completion phase='):
   a=PHASE.fullmatch(line);d=DONE.fullmatch(line)
   if a:ph.append(dict(phase=a[1],rc=int(a[2]),stat=int(a[3],16),ctl=int(a[4],16),mon=int(a[5],16),dclkstat=int(a[6],16)));idx.append(i)
   elif d:ph.append(dict(phase='conf_done',rc=int(d[1]),mon=int(d[2],16),samples=int(d[3])));idx.append(i)
   else:issues.append('malformed completion trace')
 if [p['phase'] for p in ph]!=['data_written','conf_done','dclk','user_mode'] or any(p['rc'] for p in ph):issues.append('incomplete or failing completion phases')
 elif len(guard)!=2 or not guard[0]<idx[0]<idx[-1]<guard[1] or not 1<=ph[1]['samples']<=100 or ph[1]['mon']&0x803!=0x803 or ph[1]['mon']&0x48 or ph[3]['stat']&7!=4:issues.append('unknown or unordered completion evidence')
 result.update(issues=issues,completion_phases=ph,isolated_first_config_observed=not issues,physical_access_allowed=False,provider_qualified=False,full_rc1_qualified=False);return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('uart',type=Path);a=p.parse_args();assert a.uart.is_file() and not a.uart.is_symlink() and 0<a.uart.stat().st_size<=2_000_000;print(json.dumps(review(a.uart.read_text(errors='replace')),indent=2,sort_keys=True))
