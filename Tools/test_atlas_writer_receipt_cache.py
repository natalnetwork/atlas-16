#!/usr/bin/env python3
"""Capture-only source policy, not hardware/ROM repair authority."""
from dataclasses import replace
import argparse,hashlib,subprocess,sys,tempfile,os
from pathlib import Path
from atlas_writer_receipt_cache import CaptureCache,Witness
from atlas_writer_append_damage import Receipt
from atlas_app import AppMachine,GUI
from test_atlas_protected_direct_launch import FONT,writer_image,import_font,encode_font

def run():
 f=import_font(FONT,size=14,codepoints=range(32,127));digest=hashlib.sha256(encode_font(f)).hexdigest();app=AppMachine(writer_image(),GUI,editor_services=True,editor_open=True)
 def rec(t,g):return Receipt(t,g,7,3,digest,app.frame)
 first=rec(0,1);app.key(65);second=rec(1,2);app.key(84);third=rec(0,3)
 def w(r):return Witness(r.target,r.generation,r.epoch,r.owner,r.font,True,True,True,True)
 def empty():return CaptureCache(3,7,digest)
 def primed():
  c=empty();assert c.capture(first,w(first)) and c.capture(second,w(second));return c
 c=empty();assert c.pair(w(first)) is None;assert c.capture(first,w(first));assert c.pair(w(first)) is None
 assert c.capture(second,w(second));assert c.pair(w(second))==(first,second)
 assert c.capture(third,w(third));assert c.pair(w(third))==(second,third)
 count=3
 for k,v in (('acknowledged',False),('drained',False),('restored',False),('full_render',False),('owner',4),('epoch',8),('font','0'*64),('target',0),('generation',3)):
  c=empty();assert c.capture(first,w(first));assert not c.capture(second,replace(w(second),**{k:v}));assert c.invalid and c.pair(w(second)) is None and not c.capture(first,w(first));count+=1
 for args in ((0,7,digest),(3,0,digest),(True,7,digest),(3,7,'0'*64),(3,7,'wrong')):
  try:CaptureCache(*args)
  except ValueError:count+=1
  else:raise AssertionError('invalid lifetime accepted')
 for bad in (replace(second,owner=4),replace(second,epoch=8),replace(second,font='0'*64),replace(second,generation=1),replace(second,generation=3),replace(second,target=0),replace(second,frame=object()),replace(second,frame=replace(second.frame,view=replace(second.frame.view,text='A'*56,caret=56))),replace(second,frame=replace(second.frame,view=replace(second.frame.view,caret=0)))):
  c=empty();assert c.capture(first,w(first));assert not c.capture(bad,w(bad));assert c.invalid and c.pair(w(second)) is None;count+=1
 for k,v in (('acknowledged',False),('drained',False),('restored',False),('owner',4),('epoch',8),('font','0'*64),('target',0),('generation',3)):
  c=primed();assert c.pair(replace(w(second),**{k:v})) is None and c.invalid;count+=1
 # Explicit reset/font/app/owner invalidation is irreversible for this cache.
 c=primed();c.invalidate();assert c.invalid and c.pair(w(second)) is None and not c.capture(third,w(third));count+=1
 # A receipt captured after an arbitrary full frame is never automatically
 # a repair grant: the pair is only data, not a plan or a writable address.
 c=primed();assert not hasattr(c,'repair') and not hasattr(c,'write');assert c.pair(w(second))==(first,second);count+=1
 print(f'PASS capture-only Writer receipt lifecycle {count} cases; no repair authority')
def mutations():
 src=Path(__file__).with_name('atlas_writer_receipt_cache.py');original=src.read_text()
 variants=(('omit exact frame check','not self._live(w) or not self._matches(r,w)','not self._live(w)'),
           ('allow nonalternating generations','if self._front is not None and (r.target==self._front.target or r.generation!=self._front.generation+1):','if False:'),
           ('allow unverified full capture','and w.full_render is True','and True'))
 for name,old,new in variants:
  assert original.count(old)==1
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/src.name;p.write_text(original.replace(old,new));env=dict(os.environ,PYTHONPATH=td+os.pathsep+str(src.parent)+os.pathsep+str(src.parent.parent/'Software/tools'))
   r=subprocess.run([sys.executable,'-c','from test_atlas_writer_receipt_cache import run; run()'],cwd=td,env=env,text=True,capture_output=True,timeout=10)
   assert r.returncode==1 and 'AssertionError' in r.stderr and 'ModuleNotFoundError' not in r.stderr,(name,r.returncode,r.stderr)
   print('REJECTED',name)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args();run() if not a.mutations else (run(),mutations())
