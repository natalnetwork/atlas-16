#!/usr/bin/env python3
"""Review R11 CPU1+ETR preflight; cannot grant physical authority."""
import argparse,json,re
from pathlib import Path
from review_atlas_r11_preflight_uart import review as reset_review
from review_atlas_r8_manager_uart import M
from review_atlas_r8_observer_uart import RESULT as OBS_RESULT
H='([0-9a-f]{8})'
P=H+'/'+H
ETR=re.compile('Atlas16 R11 ETR (before-config|after-config) rc=(-?[0-9]+) clk='+P+' mpu='+P+
 ' misc='+P+' cid='+('/'.join([H]*4))+':'+('/'.join([H]*4))+' id='+P+
 ' xid='+P+' cap='+P+' sts='+P+'; no bridge release')
def review(raw):
 out=reset_review(raw);issues=list(out['issues']);rows=[]
 lines=raw.replace('\r\n','\n').replace('\r','\n').splitlines()
 plain=[re.sub(r'^\[\s*\d+\.\d+\]\s*','',l.strip()) for l in lines]
 for i,l in enumerate(plain):
  if not l.startswith('Atlas16 R11 ETR '):continue
  m=ETR.fullmatch(l)
  if not m:issues.append('invalid or refused ETR observation');continue
  phase,rc,*v=m.groups();v=list(int(x,16) for x in v)
  clk,mpu,misc,cida,cidb,dev,xid,cap,sts=v[:2],v[2:4],v[4:6],v[6:10],v[10:14],v[14:16],v[16:18],v[18:20],v[20:22]
  if int(rc)!=0 or any(x[0]!=x[1] for x in (clk,mpu,misc,dev,xid,cap,sts)) or cida!=cidb:
   issues.append('unstable or refused ETR observation '+phase)
  elif clk[0]&0x30!=0x30 or mpu[0]!=2 or misc[0]&0xe000 or cida!=[0xd,0x90,5,0xb1] or dev[0]&0xc0!=0x40 or xid[0] or cap[0] or sts[0]&0x2c!=0xc:
   issues.append('ETR not observed disabled and drained '+phase)
  rows.append((i,phase,v))
 kr=out['kernel_cpu1_rows'];manager=[i for i,l in enumerate(plain) if M.fullmatch(l)];ob=[i for i,l in enumerate(plain) if l==OBS_RESULT]
 if len(rows)!=2 or [x[1] for x in rows]!=['before-config','after-config'] or len(kr)!=2 or len(manager)!=1 or len(ob)!=1:
  issues.append('missing or ambiguous ETR witnesses')
 elif not kr[0][0]<rows[0][0]<manager[0]<kr[1][0]<rows[1][0]<ob[0]:
  issues.append('wrong ETR witness order')
 return dict(out,issues=issues,r11_etr_idle_observed=not issues,etr_rows=rows,
             physical_origin_proven=False,alternate_master_proven=False,physical_access_allowed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('uart',type=Path);a=p.parse_args()
 if a.uart.is_symlink() or not a.uart.is_file() or not 0<a.uart.stat().st_size<=2_000_000:raise ValueError('bounded UART required')
 print(json.dumps(review(a.uart.read_text(errors='replace')),sort_keys=True,indent=2))
