#!/usr/bin/env python3
"""Actual native GUI_OK render-only identity proof and independent lifecycle."""
import hashlib,json
from pathlib import Path
from test_atlas_protected_direct_launch import FONT,FLAGS,profile_source,build_rom
from atlas_native_writer_gate import RESULT,OWN,MODE,BANK
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE
from build_atlas_os_overlay_candidate import SELECTOR,SCRATCH
from atlas_native_writer_identity import BASE,expected_image
import audit_atlas_writer_receipt_hooks as hooks
ROOT=Path(__file__).resolve().parents[1]
CANDIDATE_SHA='7f32136a8c3ded21a4aa33e4d46c1b7d4de62e8dd4565e2839dda5e7374dbe42'
shared=(GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE,RESULT,OWN,MODE,BANK)
allowed=set((*shared,SELECTOR,SCRATCH))
Original=hooks.Trace
instances=[];inject=False
class Trace(Original):
 def __init__(self,*a):
  super().__init__(*a);self.proof=None;self.proofs=[];self.mut=None;instances.append(self)
  self.extra={(self.labels[k][0],self.labels[k][1]):k for k in ('WR_RENDER_ID_PAGE','WR_RENDER_ID_RESUME','WR_RENDER_ID_SKIP','DOC_LEASE_ENTRY','WRITER_GATE_STOP')}
 def read(self,a):
  a&=32767
  if self.proof is not None and BASE<=a<BASE+1480:self.proof['reads'].add(a)
  return super().read(a)
 def write(self,a,v):
  a&=32767
  if self.proof is not None:
   assert a in allowed,('unexpected render proof write',self.pc,self.sel,a,v)
   self.proof['writes']+=1
  super().write(a,v)
 def step_native(self):
  sig=(self.sel if self.pc>=24576 else None,self.pc)
  name=self.watch.get(sig);extra=self.extra.get(sig)
  if name=='SHELL_APP_GUI_OK':
   assert self.proof is None and all(self.ram[a]==0 for a in shared)
   self.proof=dict(phase=self.phase,start=self.steps,selector=self.sel,bank=self.bank,sectors=len(self.requests),reads=set(),writes=0,entered=False,result=None)
   if inject and self.phase=='first-edit':
    # Change an executable word after the complete frame has been rendered;
    # restore only after read-only proof has returned. No guest runs with it.
    addr=BASE+512;self.mut=(addr,self.ram[addr]);self.ram[addr]^=1
   if inject and self.phase=='warm-edit':
    # Simulate live document marker, must skip before any gate/scratch write.
    self.mut=(3738,self.ram[3738]);self.ram[3738]=1
  if self.proof is not None:
   assert extra not in ('DOC_LEASE_ENTRY','WRITER_GATE_STOP')
   if extra=='WR_RENDER_ID_PAGE':self.proof['entered']=True
   if extra=='WR_RENDER_ID_RESUME':
    assert self.proof['entered'] and self.d in (0,1)
    self.proof['result']=self.d
   if extra=='WR_RENDER_ID_SKIP':
    p=self.proof
    assert (self.sel,self.bank,len(self.requests))==(p['selector'],p['bank'],p['sectors']) and all(self.ram[a]==0 for a in shared)
    result=p['result']
    if result==1:assert p['reads']==set(range(BASE,BASE+1480))
    if result is None:assert not p['entered'] and p['writes']==0 and not p['reads']
    p['retirements']=self.steps-p.pop('start');p['reads']=len(p['reads']);self.proofs.append(p)
    if self.mut is not None:
     addr,value=self.mut;self.ram[addr]=value;self.mut=None
    self.proof=None
  if name=='SHELL_APP_GUI_OK' and self.ram[14109]!=2:
   # The original hook oracle is Writer-specific. The separate foreign-app
   # case uses the same loader and raster oracle but not its Writer assertion.
   saved=self.watch.pop(sig)
   try:super().step_native()
   finally:self.watch[sig]=saved
  else:super().step_native()
def run():
 global inject
 flags=dict(**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=True,protected_app_errors=True,writer_damage_code_candidate=True,writer_render_identity_candidate=True)
 candidate=build_rom(profile_source(FONT,True),**flags);raw,meta,l,r,g=candidate
 assert hashlib.sha256(raw).hexdigest()==CANDIDATE_SHA and r['common_linked_words']==24070 and r['page6_words']==8043
 old=hooks.native.build;oldtrace=hooks.Trace
 results=[]
 try:
  hooks.native.build=lambda *args,**kwargs:candidate;hooks.Trace=Trace
  for inject in (False,True):
   instances.clear();report=hooks.run(expected_pin=CANDIDATE_SHA,expected_common=24070)
   m=instances[0];assert m.proof is None and m.mut is None
   expected=[1,0,None,1] if inject else [1,1,1,1]
   assert [p['result'] for p in m.proofs]==expected,m.proofs
   old_report=json.loads((ROOT/'Spec/atlas_writer_receipt_hooks_v1.json').read_text())
   for key in ('presented','observed_hook_counts','writer_graphics_entries','native_receipt_storage'):assert report[key]==old_report[key],key
   print('PASS actual GUI render-only identity', 'injected wrong image and busy document' if inject else 'all four real Writer frames',json.dumps(m.proofs,sort_keys=True),flush=True);results.append(m.proofs)
 finally:hooks.native.build=old;hooks.Trace=oldtrace;inject=False
 # Existing save proof still selects the original continuation, never
 # the render continuation. Compare exact protected state at the split.
 import struct
 from test_atlas_native_writer_gate import harness
 from atlas_writer_render_identity import BASE as PREDECESSOR
 from atlas_edit_app import editor_image
 prior=build_rom(profile_source(FONT,True),**{**flags,'writer_render_identity_candidate':False})
 assert hashlib.sha256(prior[0]).hexdigest()==PREDECESSOR
 for image,want in ((expected_image(),'DOC_LEASE_ENTRY'),(editor_image(writer=True,seeded=True),'WRITER_GATE_DONE')):
  paired=[]
  for rom_tuple in (prior,candidate):
   im,_,labels,_,_=rom_tuple;cpu=harness(image,struct.unpack('<90112H',im),labels)
   stop,n=cpu.execute('WRITER_GATE_ENTRY',('DOC_LEASE_ENTRY','WRITER_GATE_DONE','WRITER_GATE_STOP','FAIL'))
   assert stop==want,(stop,want)
   paired.append((stop,cpu.ram[RESULT],cpu.d,cpu.data_sel,cpu.ram[14752:16384],cpu.banks,{a:cpu.ram[a] for a in shared if a not in (SAVE_PAGE,SAVE_D)}))
  assert paired[0]==paired[1]
 print('PASS existing document identity dispatch unchanged for exact and wrong image',flush=True)
 from package_atlas_native_boot_disk import content
 from test_atlas_protected_app_errors import build_image,frame,import_font
 from atlas_app import AppMachine,GUI
 from test_atx3_banked import frame_ddr
 from test_atx3_gui_render import raster
 font=import_font(FONT,size=14,codepoints=range(32,127));files=content(FONT);disk=build_image(files)
 for name,x,origin in (('EDIT.ATX',260,1),('CALC.ATX',500,3)):
  m=Trace(raw,l,disk,font);m.desktop();m.ram[189]=0;m.ram[44]=0;m.ram[45:50]=[0]*5;m.ram[3000]=0;m.phase='launch';m.click(x,300);m.until_app()
  app=AppMachine(files[name],GUI,editor_services=False,editor_open=False)
  assert m.ram[14109]==origin and frame_ddr(m,m.ram[2806])==app.frame and frame(m)==raster(app.frame,font,view_pitch=16)
  assert len(m.proofs)==1 and m.proofs[0]['result'] is None and m.proofs[0]['writes']==0
  m.close_app()
  print('PASS foreign graphics app skipped proof',name,flush=True)
 print('PASS exact GUI/TEXT/F1 reference frames; no document lease invoked and no external writes from the proof; candidate only',flush=True)
if __name__=='__main__':run()
