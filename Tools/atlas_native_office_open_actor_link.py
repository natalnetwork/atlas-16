"""AON1 explicit source-only native scheduler and dedicated OPEN actor.
No physical allocation, production grant, or board image permission.
"""
import hashlib
from pathlib import Path
from atlas_native_office_open_scheduler_link import build as prior, PIN as PARENT
from atlas_native_office_open_link import context,TRAP
from atlas_dos_metadata import check_ne,branch_equal
from atlas_modal_alert_link import nonzero
import atlas_dos_native_check as n
PIN="28276ebd4a3773545de98b4823f3d6187e41a5b7813f87aa4cb92c965b1d481c"
ACTOR=26346
def build(font):
 original=n.partition;captured=[]
 def cap(h,**o):
  r=original(h,**o)
  if '(AOL_READ)' in h:captured.append((h,o,r))
  return r
 n.partition=cap
 try:_,base=prior(font)
 finally:n.partition=original
 assert len(captured)==1 and captured[0][2][0]==base[0] and hashlib.sha256(base[0]).hexdigest()==PARENT
 h,o,_=captured[0];o=dict(o);p=o['extra_monitor']
 def rep(s,old,new):
  assert s.count(old)==1,old
  return s.replace(old,new,1)
 for tag in ('ENTRY','RETURN'):
  old=context(tag);new=old
  # The inactive older snapshot state may be either unmounted or inert.
  state_ok='AON_INERT_'+tag
  new=rep(new,check_ne(3521,2,TRAP),f'@3521\nD=M\n@{state_ok}\nD;JEQ\n@4\nD=D-A\n@{TRAP}\nD;JNE\n({state_ok})\n')
  # Never fake or borrow the earlier owner-published legacy grant.
  new=rep(new,check_ne(3254,1,TRAP),nonzero([3254,3341,3527,3529],TRAP))
  new=rep(new,branch_equal(3610,3527,TRAP),'')
  new=rep(new,branch_equal(2805,3529,TRAP),'')
  start='@2805\nD=M-1\n@WRITER_MODE_OFFICE_OPEN_'+tag+'\nD;JEQ\nD=D-1\n@'+TRAP+'\nD;JNE\n(WRITER_MODE_OFFICE_OPEN_'+tag+')\n'
  new=rep(new,start,check_ne(2805,2,TRAP))
  # Dedicated actor status is a new isolated read-only fixture, not
  # any canonical address. It must be exact at the protected read PC.
  new=f'@26346\n(AON_ACTOR_{tag}_READ)\nD=M\nD=D-1\n@{TRAP}\nD;JNE\n'+new
  p=rep(p,old,new)
 o['extra_monitor']=p
 new=original(h,**o)
 assert hashlib.sha256(new[0]).hexdigest()==PIN
 assert new[3]["common_linked_words"]==24575 and new[3]["page2_words"]==6903
 return base,new
