#!/usr/bin/env python3
"""Independent exact two-surface oracle for narrow append/delete damage plans."""
from dataclasses import replace
from test_atlas_protected_direct_launch import FONT,writer_image,import_font,encode_font
from atlas_app import AppMachine,GUI
from test_atx3_gui_render import raster
from atlas_writer_dirty import replay,NWORDS
import hashlib,struct

def run():
 from atlas_writer_append_damage import Receipt,plan
 f=import_font(FONT,size=14,codepoints=range(32,127));digest=hashlib.sha256(encode_font(f)).hexdigest();app=AppMachine(writer_image(),GUI,editor_services=True,editor_open=True)
 # Avoid quadratic raster recomputation in the independent oracle.
 def image(fr):
  b=raster(fr,f,view_pitch=14);return struct.unpack(f'>{NWORDS}H',b)
 def rec(target,generation,fr):return Receipt(target,generation,7,3,digest,fr)
 frames=[app.frame]
 for c in 'ATLAS':app.key(ord(c));frames.append(app.frame)
 for _ in range(3):app.key(8);frames.append(app.frame)
 # Both physical surfaces have distinct acknowledged generations.
 back,front=rec(0,1,frames[0]),rec(1,2,frames[1]);surfaces={0:image(back.frame),1:image(front.frame)}
 maxwrites=0;count=0
 for n,fr in enumerate(frames[2:],3):
  candidate=rec(back.target,n,fr)
  operations=plan(back,front,candidate,f,drained=True,owner=3,epoch=7,front_generation=front.generation,back_generation=back.generation)
  assert operations is not None,('unexpected full rendering',fr.view)
  assert len(operations)<=512;maxwrites=max(maxwrites,len(operations))
  oldfront=surfaces[front.target];back_image=surfaces[back.target];patched=replay(back_image,operations)
  assert patched==image(fr) and surfaces[front.target]==oldfront
  for a,mask,value in operations:assert 0<=a<NWORDS and (value&~mask)==0
  surfaces[back.target]=patched;back,front=front,candidate;count+=1
 # Misidentified/stale ownership, incorrect target or geometry, scrolling,
 # text splice, non-end caret, corrupt font: fallback before any writes.
 c=rec(back.target,front.generation+1,front.frame);args=dict(drained=True,owner=3,epoch=7,front_generation=front.generation,back_generation=back.generation)
 for k,v in (('drained',False),('owner',4),('epoch',8),('front_generation',99),('back_generation',99)):
  assert plan(back,front,c,f,**(args|{k:v})) is None
 for bad in (replace(c,target=front.target),replace(c,font='0'*64),replace(c,generation=front.generation),replace(c,frame=replace(c.frame,viewport=(0,0,854,480))),replace(c,frame=replace(c.frame,view=replace(c.frame.view,caret=0))),replace(c,frame=replace(c.frame,view=replace(c.frame.view,text='X'+c.frame.view.text,caret=len(c.frame.view.text)+1))),replace(c,frame=replace(c.frame,view=replace(c.frame.view,text='A'*100,caret=100)))):
  assert plan(back,front,bad,f,**args) is None,bad
  # Mixed deterministic append/backspace stream; every accepted patch
 # is applied to the actual older back surface and compared in full.
 import random
 rng=random.Random(2027);app=AppMachine(writer_image(),GUI,editor_services=True,editor_open=True)
 back=rec(0,1,app.frame);app.key(65);front=rec(1,2,app.frame)
 surfaces={0:image(back.frame),1:image(front.frame)};accepted=0
 for n in range(3,203):
  if len(app.frame.view.text)>48 or (app.frame.view.text and rng.random()<0.45):app.key(8)
  else:app.key(ord(rng.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ')))
  c=rec(back.target,n,app.frame);args=dict(drained=True,owner=3,epoch=7,front_generation=front.generation,back_generation=back.generation)
  ops=plan(back,front,c,f,**args);expected=image(c.frame)
  if ops is not None:
   patched=replay(surfaces[back.target],ops);assert patched==expected
   mask={a:m for a,m,_ in ops}
   for a in mask:assert ((surfaces[back.target][a]^patched[a])&~mask[a])==0
   maxwrites=max(maxwrites,len(ops));accepted+=1
  else:patched=expected # exact independent full redraw fallback in fixture
  surfaces[back.target]=patched;back,front=front,c
 # Deliberately changed text mode / font or non-tail edit must fall back.
 assert plan(back,front,replace(rec(back.target,front.generation+1,front.frame),frame=replace(front.frame,mode=1)),f,drained=True,owner=3,epoch=7,front_generation=front.generation,back_generation=back.generation) is None
 assert accepted>100
 print('PASS',count,'deterministic alternating and',accepted,'random accepted full-frame comparisons; maximum',maxwrites,'masked word operations; 13 invalid requests fall back')
if __name__=='__main__':run()
