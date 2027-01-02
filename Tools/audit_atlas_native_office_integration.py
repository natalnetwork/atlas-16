"""Read-only exact protected ROM reference inventory; not a RAM allocation proof."""
from collections import Counter
import argparse,contextlib,hashlib,io,json
import atlas_dos_native_check as native
from test_atlas_protected_app_errors import FONT,FLAGS,profile_source
from hackasm import strip_line
from pathlib import Path

from atlas_native_office_wire import source
from atlas_atx3_banked import first_pass
def audit(font):
 pin='d1f77b9b0105e1320947875d13d2dfe4bce39af182d27948eac9778df856ff9e'
 orig=native.partition; captured=[]
 def wrap(h,**opts):
  result=orig(h,**opts);captured.append((h,opts,result[0]));return result
 native.partition=wrap
 try:
  with contextlib.redirect_stdout(io.StringIO()):
   raw,_,loc,report,_=native.build(profile_source(font,True),**FLAGS,protected_desktop_menu_font=font,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True)
 finally:native.partition=orig
 assert hashlib.sha256(raw).hexdigest()==pin and raw==captured[-1][2]
 h,opts,_=captured[-1];frags={'legacy':h,'common':opts['extra_common'],'page3':opts['extra_page'],'page2':opts['extra_monitor'],**{f'page{i+4}':s for i,s in enumerate(opts['extra_pages'])}}
 ranges={'office_words':(3732,3851),'frame_request':(4096,4377),'frame_reply':(4380,4441),'frame_scratch':(4500,4519),'current_projection':(5500,6011),'current_chunk':(6012,6267),'compact_chunk':(5650,5905)}
 res={}
 for k,(a,b) in ranges.items():
  by=Counter();writes=Counter();addrs=set();example=[]
  for name,p in frags.items():
   t=[strip_line(s).replace(' ','') for s in p.splitlines() if strip_line(s)];label='?'
   for i,w in enumerate(t[:-1]):
    if w.startswith('('):label=w[1:-1]
    if w.startswith('@') and w[1:].isdigit() and a<=int(w[1:])<=b:
     addrs.add(int(w[1:]));by[name]+=1
     v=t[i+1]
     if '=' in v and 'M' in v.split('=')[0]:writes[name]+=1;example.append((name,label,int(w[1:]),v))
  res[k]={'range':[a,b],'direct_reference_count':sum(by.values()),'distinct':len(addrs),'fragments':dict(by),'direct_write_count':sum(writes.values()),'direct_write_fragments':dict(writes),'example_writes':example[:12]}
 labels=first_pass(source().splitlines());print(json.dumps({'pin':pin,'common_free':24576-report['common_linked_words'],'pages_free':[8192-report[f'page{i}_words'] for i in range(8)],'refs':res,'gate_labels':{k:loc[k] for k in ('ATX3_EVENT','ATX3_LOAD','ATX3_OK','DOC_LEASE_ENTRY','DOCW_START','DOC_LEASE_RESUME','WRITER_GATE_ENTRY','WRITER_GATE_RETURN')},'fixture_wire_and_frozen_words':labels['OFFW_SUCCESS']+2-labels['OFFICE_FREEZE'],'warning':'Direct numeric references only, not dynamic addresses or proof of memory lifetime.'},indent=2))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--font',type=Path,default=FONT);a=p.parse_args();audit(a.font)
