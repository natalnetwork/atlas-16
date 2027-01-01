#!/usr/bin/env python3
"""Independently verify real vendor reset-pin comparison without executing archive files."""
import csv,hashlib,io,sys,tarfile
from collections import Counter
from pathlib import Path
EXPECTED='1d597ed938699e610003ba94e022c401a69f7d8f1ae48afb40df4b6e15bbe30e'
def review(p):
 assert hashlib.sha256(p.read_bytes()).hexdigest()==EXPECTED,'not exact authorized experiment'
 def table(t,n):
  f=t.getmember(n);assert f.isfile() and 0<f.size<4_000_000
  return list(csv.DictReader(io.StringIO(t.extractfile(f).read().decode()),delimiter='\t'))
 with tarfile.open(p,'r:gz') as t:
  before=table(t,'trial/baseline.tsv');after=table(t,'trial/pinsetup.tsv');inline=table(t,'trial/inline/inline.tsv')
  assert after==inline,'direct read_sdc result differs'
  assert len(before)==1296 and len(after)==832
  def rows(a,clock,kind):return [r for r in a if r['clock']==clock and r['kind']==kind and int(r['count'])>0]
  def minimum(a):return min(float(r['slack']) for r in a)
  assert {r['corner'] for r in after}=={'SH','SC','FH','FC'}
  assert len(rows(before,'sys','recovery'))==480 and not rows(after,'sys','recovery')
  assert not rows(before,'sys','setup') and not rows(before,'sys','hold') and not rows(after,'sys','setup') and not rows(after,'sys','hold')
  removal=rows(after,'sys','removal');assert len(removal)==480 and removal==rows(before,'sys','removal') and minimum(removal)==0.298
  local=[r for r in after if r['clock']=='pix'];assert local==[r for r in before if r['clock']=='pix']
  assert len(rows(after,'pix','recovery'))==120 and len(rows(after,'pix','removal'))==120
  assert minimum(rows(after,'pix','setup'))==9.149 and minimum(rows(after,'pix','hold'))==0.269
  print('PASS exact R6 actual pin proof: 480 system removal pairs retained, zero recovery, all local paths identical, stage setup +9.149 hold +0.269, no physical release')
if __name__=='__main__':review(Path(sys.argv[1]))
