#!/usr/bin/env python3
"""Pure packed metadata tests; no actual native storage allocation."""
from dataclasses import replace
from atlas_writer_marker_state import Marker,begin,MAX
A=(8,0x10007,0)
checks=0
def ck(x):
 global checks;checks+=1;assert x
def prep(m,front,target,**kw):return m.prepare(*A,front,target,**dict(trusted=True,drained=True,**kw))
def commit(m,target,gen,**kw):return m.commit(*A,target,gen,target,**dict(trusted=True,verified=True,drained=True,**kw))
def pair(m,front,**kw):return m.pair(*A,front,**dict(trusted=True,drained=True,font_exact=True,**kw))
m=begin(*A,2,trusted=True);ck(m and Marker.parse(m.pack())==m and Marker.parse((0,)*16) is None)
p=prep(m,2,0);ck(p and p.pending==0 and p.generation==1 and p.gens==(0,0))
ck(pair(p,0) is None);a=commit(p,0,1);ck(a.gens==(1,0) and pair(a,0) is None)
p=prep(a,0,1);ck(p.gens==(1,0) and p.pending==1)
b=commit(p,1,2);ck(b.gens==(1,2) and pair(b,1)==(0,1,1,2))
for m in (a,b,prep(b,1,0)):ck(Marker.parse(m.pack())==m)
p=prep(b,1,0);ck(p.gens==(0,2) and pair(p,1) is None)
ck(commit(p,0,2) is None);ck(p.commit(*A,0,3,1,trusted=True,verified=True,drained=True) is None)
ck(p.commit(*A,0,3,0,trusted=True,verified=False,drained=True) is None)
ck(p.abort(trusted=True,uncertain=True) is None);c=p.abort(trusted=True,uncertain=False);ck(c.gens==(0,2) and c.generation==3 and pair(c,1) is None)
d=commit(prep(c,1,0),0,4);ck(pair(d,0) is None)
e=commit(prep(d,0,1),1,5);ck(pair(e,1)==(0,4,1,5))
for kwargs in (dict(trusted=False,drained=True,font_exact=True),dict(trusted=True,drained=False,font_exact=True),dict(trusted=True,drained=True,font_exact=False)):
 ck(e.pair(*A,1,**kwargs) is None)
ck(e.pair(9,A[1],0,1,trusted=True,drained=True,font_exact=True) is None)
ck(e.pair(8,A[1],1,1,trusted=True,drained=True,font_exact=True) is None)
ck(prep(replace(e,generation=MAX),1,0) is None)
for idx in (0,6,12,15):
 w=list(e.pack());w[idx]=65535
 try:Marker.parse(w)
 except ValueError:ck(True)
 else:raise AssertionError(idx)
# Pending fields, valid bits and zero encoding cannot lie.
w=list(p.pack());w[14]^=1
try:Marker.parse(w)
except ValueError:ck(True)
else:raise AssertionError('stale pending generation')
w=list(e.pack());w[6]=0
try:Marker.parse(w)
except ValueError:ck(True)
else:raise AssertionError('valid bit mismatch')
ck(begin(0,1,0,2,trusted=True) is None);ck(begin(*A,2,trusted=False) is None)
drop=e.drop(*A,0,trusted=True,drained=True)
ck(drop and drop.front==0 and drop.generation==e.generation and drop.gens==(0,0) and drop.pending is None)
ck(pair(drop,0) is None and e.drop(*A,2,trusted=True,drained=True) is None)
ck(e.drop(*A,0,trusted=False,drained=True) is None)
rebind=e.rebind(8,A[1],1,0,trusted=True,drained=True)
ck(rebind and rebind.font==1 and rebind.generation==e.generation and rebind.gens==(0,0) and rebind.front==0)
ck(e.rebind(9,A[1],1,0,trusted=True,drained=True) is None)
ck(begin(*A,True,trusted=True) is None)
ck(m.prepare(*A,m.front,True,trusted=True,drained=True) is None)
# Deterministic stress of alternating success, abort and serialization:
# no pair may cross an uncommitted generation or wrong front.
import random
rng=random.Random(222);x=begin(*A,2,trusted=True)
for i in range(500):
 target=0 if x.front==2 else 1-x.front
 q=x.prepare(*A,x.front,target,trusted=True,drained=True);ck(q is not None and q.gens[target]==0 and Marker.parse(q.pack())==q)
 if rng.randrange(5)==0:
  x=q.abort(trusted=True,uncertain=False);ck(x is not None and pair(x,x.front) is None)
 else:
  x=commit(q,target,q.generation);ck(x is not None and x.front==target and Marker.parse(x.pack())==x)
  actual=pair(x,x.front);other=x.gens[1-x.front]
  ck((actual is not None)==(other!=0 and x.gens[x.front]==other+1))
print('PASS proposed pure receipt marker' ,checks,'checks; no allocation or grant')
