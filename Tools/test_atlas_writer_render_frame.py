#!/usr/bin/env python3
"""Actual native GUI_OK → exact proof → read-only frame extraction → scrub."""
import hashlib,json
from pathlib import Path
from test_atlas_protected_direct_launch import FONT,FLAGS,profile_source,build_rom
from atlas_native_writer_gate import RESULT,OWN,MODE,BANK
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE
from build_atlas_os_overlay_candidate import SELECTOR,SCRATCH
from atlas_writer_render_frame import PTR,RETURN,LO,HI,STATUS,LENGTH,TEXT
from test_atx3_banked import frame_ddr
import audit_atlas_writer_receipt_hooks as hooks
ROOT=Path(__file__).resolve().parents[1]
CANDIDATE_SHA="0bccb421036b2ef9544385294ea999be34511da11e172a98c3314a0fbe2a27c1"
Original=hooks.Trace
shared=(GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE,RESULT,OWN,MODE,BANK)
allowed={*shared,SELECTOR,SCRATCH,0x6430,PTR,RETURN,*range(LO,HI+1)}
instances=[];inject=False
class Trace(Original):
 def __init__(self,*a):
  super().__init__(*a);self.capture=None;self.captures=[];self.mut=None;instances.append(self)
  self.extra={(self.labels[k][0],self.labels[k][1]):k for k in ('WR_RENDER_FRAME_PAGE','WR_RENDER_FRAME_OBSERVED','WR_RENDER_FRAME_SCRUBBED','WR_RENDER_ID_RESUME','WR_RENDER_ID_SKIP','DOC_LEASE_ENTRY','WRITER_GATE_STOP')}
 def read(self,a):
  a&=32767
  if self.capture is not None and 28672<=a<=32767:
   assert self.bank==0x40d2+self.ram[2806] and a-28672<400,('unexpected frame capture source',a,self.bank,self.pc)
   self.capture['reads']+=1
  return super().read(a)
 def write(self,a,v):
  a&=32767
  if self.capture is not None:
   assert a in allowed,('unexpected frame capture write',self.pc,self.sel,a,v)
   if a==0x6430:
    self.capture['selects'].append(v);assert v in (0x40d2+self.ram[2806],self.capture['bank'])
   self.capture['writes']+=1
  super().write(a,v)
 def step_native(self):
  sig=(self.sel if self.pc>=24576 else None,self.pc);name=self.watch.get(sig);extra=self.extra.get(sig)
  if name=='SHELL_APP_GUI_OK':
   assert self.capture is None and all(self.ram[a]==0 for a in shared)
   f=frame_ddr(self,self.ram[2806])
   self.capture=dict(phase=self.phase,start=self.steps,selector=self.sel,bank=self.bank,sectors=len(self.requests),text=f.view.text,caret=f.view.caret,reads=0,selects=[],writes=0,entered=False,status=None,proof=None,scrubbed=False)
   if inject and self.phase=='warm-edit':
    self.mut=('ram',3738,self.ram[3738]);self.ram[3738]=1
  if self.capture is not None:
   assert extra not in ('DOC_LEASE_ENTRY','WRITER_GATE_STOP')
   p=self.capture
   if extra=='WR_RENDER_FRAME_PAGE':
    p['entered']=True
    if inject and self.phase=='first-edit':
     bank=210+self.ram[2806];off=260;self.mut=('frame',(bank,off),self.banks[bank][off]);self.banks[bank][off]^=1
   if extra=='WR_RENDER_FRAME_OBSERVED':
    p['status']=self.ram[STATUS]
    assert p['entered'] and self.bank==p['bank']
    if p['status']==0:
     raw=list(map(ord,p['text']))
     assert p['caret']==len(raw)<56 and self.ram[LENGTH]==len(raw) and self.ram[TEXT:TEXT+56]==raw+[0]*(56-len(raw)) and p['reads']==153+len(raw)
    else:
     assert p['status']==1 and self.ram[LENGTH]==0 and not any(self.ram[TEXT:TEXT+56])
    if self.mut and self.mut[0]=='frame':
     _,(b,off),v=self.mut;self.banks[b][off]=v;self.mut=None
   if extra=='WR_RENDER_FRAME_SCRUBBED':
    assert p['entered'] and self.ram[PTR]==self.ram[RETURN]==0 and not any(self.ram[LO:HI+1]);p['scrubbed']=True
   if extra=='WR_RENDER_ID_RESUME':
    p['proof']=self.d;assert p['scrubbed'] and self.d==int(p['status']==0)
   if extra=='WR_RENDER_ID_SKIP':
    assert (self.sel,self.bank,len(self.requests))==(p['selector'],p['bank'],p['sectors']) and all(self.ram[a]==0 for a in shared)
    if p['entered']:assert p['scrubbed'] and p['selects']==[0x40d2+self.ram[2806],p['bank']]
    else:assert not p['reads'] and not p['writes'] and not p['selects'] and p['proof'] is None
    if self.mut:
     kind,addr,value=self.mut;assert kind=='ram';self.ram[addr]=value;self.mut=None
    p['retirements']=self.steps-p.pop('start');self.captures.append(p);self.capture=None
  super().step_native()
def run():
 global inject
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True,writer_damage_code_candidate=True,writer_render_identity_candidate=True,writer_render_frame_candidate=True)
 candidate=build_rom(profile_source(FONT,True),**flags);raw,meta,l,r,g=candidate
 assert hashlib.sha256(raw).hexdigest()==CANDIDATE_SHA and (r['common_linked_words'],r['page4_words'],r['page6_words'])==(24102,7359,8100)
 old=hooks.native.build;oldtrace=hooks.Trace
 try:
  hooks.native.build=lambda *args,**kwargs:candidate;hooks.Trace=Trace
  for inject in (False,True):
   instances.clear();report=hooks.run(expected_pin=CANDIDATE_SHA,expected_common=24102)
   m=instances[0];assert m.capture is None and m.mut is None
   expected=[0,1,None,0] if inject else [0]*4
   assert [p['status'] for p in m.captures]==expected,m.captures
   base=json.loads((ROOT/'Spec/atlas_writer_receipt_hooks_v1.json').read_text())
   for key in ('presented','observed_hook_counts','writer_graphics_entries','native_receipt_storage'):assert report[key]==base[key],key
   print('PASS actual live read-only frame extraction','with static mismatch and pending marker' if inject else 'all four real Writer GUI frames',json.dumps(m.captures,sort_keys=True),flush=True)
 finally:hooks.native.build=old;hooks.Trace=oldtrace;inject=False
 # Real newline creates an out-of-scope multiline view; ordinary rendering
 # must remain the exact full frame and the native extractor reject it.
 from package_atlas_native_boot_disk import content
 from test_atlas_protected_app_errors import build_image,frame,import_font
 from atlas_app import AppMachine,GUI
 from test_atx3_gui_render import raster
 font=import_font(FONT,size=14,codepoints=range(32,127));files=content(FONT);disk=build_image(files)
 m=Trace(raw,l,disk,font);m.desktop();m.ram[189]=0;m.ram[44]=0;m.ram[45:50]=[0]*5;m.ram[3000]=0;m.phase='launch';m.click(390,300);m.until_app()
 app=AppMachine(files['WRITER.ATX'],GUI,editor_services=True,editor_open=True)
 for key in (65,10):
  app.key(key);m.phase='newline' if key==10 else 'edit';before=m.ram[24];m.keyboard=key;m.poll();m.keyboard=0
  for _ in range(25000):
   m.poll()
   if m.ram[24]!=before and m.ram[155]==14 and m.ram[2785]==1:break
  else:raise AssertionError('key timeout')
  assert frame_ddr(m,m.ram[2806])==app.frame and frame(m)==raster(app.frame,font,view_pitch=14)
 assert [p['status'] for p in m.captures]==[0,0,1]
 print('PASS actual multiline fallback exact full raster, read-only capture declined and scrubbed',flush=True)
 print('PASS candidate full GUI proof/extract/scrub with no external data writes or persistent receipt',flush=True)
if __name__=='__main__':run()
