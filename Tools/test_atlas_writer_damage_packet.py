#!/usr/bin/env python3
"""Three-word packed damage operation format, exact source-only reference."""
import random,hashlib
from atlas_writer_damage_packet import encode_ops,decode_ops,OPS_WORDS,MAX_OPS,RESERVED_END
from atlas_writer_dirty import NWORDS
from atlas_writer_append_damage import Receipt,plan
from test_atlas_protected_direct_launch import FONT,writer_image,import_font,encode_font
from atlas_app import AppMachine,GUI

def main():
 assert (MAX_OPS,OPS_WORDS,RESERVED_END)==(512,1536,3739);checks=0
 def good(ops):
  nonlocal checks
  data=encode_ops(ops);assert len(data)==OPS_WORDS and decode_ops(data,len(ops))==tuple(ops);checks+=1;return data
 def bad(ops):
  nonlocal checks
  try:encode_ops(ops)
  except ValueError:checks+=1;return
  raise AssertionError(('accepted invalid operation',ops))
 def invalid(words,count):
  nonlocal checks
  try:decode_ops(words,count)
  except ValueError:checks+=1;return
  raise AssertionError(('accepted invalid encoding',count))
 good([]);data=good([(0,255,1),(65535,65280,0x1200),(65536,65535,0xabcd),(NWORDS-1,255,0)])
 assert data[:12]==(0,4,1,65535,8,0x1200,0,13,0xabcd,(NWORDS-1)&65535,4|((NWORDS-1)>>16),0)
 good([(i,65535,i) for i in range(512)])
 for ops in ([(0,1,1)],[(0,0,0)],[(0,255,256)],[(0,65280,1)],[(0,65535,65536)],[(NWORDS,255,0)],[(-1,255,0)],[(1,255,0),(0,255,0)],[(0,255,0),(0,65280,0)],[(i,255,0) for i in range(513)],[(True,255,0)],[(0,255,-1)]):bad(ops)
 for i,v,count in ((1,0,4),(1,0x8004,4),(2,0xffff,4),(3,0,4),(4,4,4),(11,256,4),(12,1,4),(9,65535,4),(1,0x10000,4)):
  m=list(data);m[i]=v;invalid(m,count)
 for n in (-1,513,True,3,5):invalid(data,n)
 invalid(data[:-1],4);invalid(data+(0,),4)
 # A structurally valid but different operation is not authenticated by
 # this format. Independent planned-operation equality remains mandatory.
 altered=list(data);altered[10]=15;assert decode_ops(altered,4)!=decode_ops(data,4);checks+=1
 rng=random.Random(222)
 for _ in range(100):
  n=rng.randrange(513);ops=[]
  for a in sorted(rng.sample(range(NWORDS),n)):
   m=rng.choice([255,65280,65535]);ops.append((a,m,rng.randrange(65536)&m))
  good(ops)
 f=import_font(FONT,size=14,codepoints=range(32,127));digest=hashlib.sha256(encode_font(f)).hexdigest();app=AppMachine(writer_image(),GUI,editor_services=True,editor_open=True)
 def rec(t,g):return Receipt(t,g,7,3,digest,app.frame)
 back=rec(0,1);app.key(65);front=rec(1,2);accepted=0
 for n,k in enumerate((84,76,65,83,8,8,8),3):
  app.key(k);current=rec(back.target,n);ops=plan(back,front,current,f,drained=True,owner=3,epoch=7,front_generation=front.generation,back_generation=back.generation);assert ops is not None;good(ops);accepted+=len(ops);back,front=front,current
 assert accepted==593
 print(f'PASS packed three-word damage operation format: {checks} checks, {accepted} actual reference-plan operations, 512 maximum slots; no authority or allocation')
if __name__=='__main__':main()
