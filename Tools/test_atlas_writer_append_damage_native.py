#!/usr/bin/env python3
"""Compare proposed tail repair to actual linked protected Writer full frames.

Only full native ROM rendering executes. Partial patch replay is an
independent reference; no new native repair, physical access or timings.
"""
import hashlib,struct,argparse,json,random
from pathlib import Path
from atlas_writer_append_damage import Receipt,plan
from atlas_writer_receipt_cache import CaptureCache,Witness
from atlas_writer_dirty import replay,NWORDS
from test_atlas_protected_app_errors import Native,FONT,FLAGS,profile_source,build_rom,frame,import_font,encode_font,build_image
from test_atlas_protected_direct_launch import writer_image
from test_atx3_banked import frame_ddr
from test_atx3_gui_render import raster
from atlas_app import AppMachine,GUI

def run(fixture=None):
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True)
 raw,_,l,_,_=build_rom(profile_source(FONT,True),**flags)
 font=import_font(FONT,size=14,codepoints=range(32,127));fontblob=encode_font(font);digest=hashlib.sha256(fontblob).hexdigest();image=writer_image()
 m=Native(raw,l,build_image({'WRITER.ATX':image,'ATLAS.FNT':fontblob}),font);m.desktop();m.click(390,300);m.until_app()
 app=AppMachine(image,GUI,editor_services=True,editor_open=True);owner=m.ram[3610];assert owner>0
 cache=CaptureCache(owner,1,digest);prior=None
 def snap(n):
  nonlocal prior
  actual=frame_ddr(m,m.ram[2806]);p=frame(m);assert actual==app.frame and p==raster(app.frame,font,view_pitch=14)
  assert m.ram[3610]==owner and m.ram[9905]==2 and m.mode and 0 not in m.mode_requests
  receipt=Receipt(m.front,n,1,owner,digest,actual)
  # Independent functional full-frame/ownership comparison above is the
  # model witness, not physical scanout or lifetime authorization.
  witness=Witness(m.front,n,1,owner,digest,True,True,True,True)
  assert cache.capture(receipt,witness)
  assert cache.pair(witness)==(None if prior is None else (prior,receipt))
  prior=receipt
  return receipt,struct.unpack(f'>{NWORDS}H',p)
 def key(k):
  initial=m.steps;start=m.starts;m.keyboard=k;m.poll();m.keyboard=0
  for n in range(25000):
   m.poll()
   if m.ram[155]==14 and m.ram[2785]==1:break
  else:raise AssertionError('writer event timeout')
  app.key(k);return m.steps-initial,m.starts-start
 back,old=snap(1);key(65);front,active=snap(2);actual_surfaces={back.target:old,front.target:active}
 maxwords=0;count=0;rows=[];groups=[];rng=random.Random(854)
 for n,k in enumerate((84,76,65,83,8,8,8),3):
  cycles,blits=key(k);current,pixels=snap(n)
  ops=plan(back,front,current,font,drained=True,owner=owner,epoch=1,front_generation=front.generation,back_generation=back.generation)
  assert ops is not None,app.frame.view
  original=actual_surfaces[back.target];start=len(rows)
  for addr,mask,value in ops:
   b,o=divmod(addr,4096);oldword=original[addr];expected=(oldword&~mask)|value
   rows.append((back.target,front.target,b,o,mask,value,1,1,0,0,0,0x8004,0,0,0,oldword,expected,(0x40000 if back.target==0 else 0x80000)+addr,int(mask!=65535),rng.randrange(16384)))
  groups.append(dict(event=n,start=start,end=len(rows),full_instructions=cycles,full_blits=blits))
  recovered=replay(original,ops)
  assert recovered==pixels and actual_surfaces[front.target]==active
  maxwords=max(maxwords,len(ops));count+=1
  print('actual full native writer instruction count',cycles,'blits',blits,'reference masked word operations',len(ops),'text',app.frame.view.text,flush=True)
  actual_surfaces[back.target]=pixels;back,front=front,current;active=pixels
 print('PASS',count,'real native full frames equal proposed independent repair; max',maxwords,'packed words; nine capture-only receipts; no actual partial render timed',flush=True)
 if fixture is not None:
  assert fixture.is_dir() and not (fixture/'cases').exists() and not (fixture/'groups.json').exists()
  (fixture/'cases').write_text(str(len(rows))+'\n'+''.join(' '.join(map(str,row))+'\n' for row in rows))
  (fixture/'groups.json').write_text(json.dumps(groups,indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path);a=p.parse_args();run(a.fixture)
