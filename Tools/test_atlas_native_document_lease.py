"""Actual linked native Writer identity/capture/hold/release candidate.
The independently trusted HPS ACK is a fixture, not a physical service.
"""
import argparse,hashlib,struct
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import OPTS
from test_atlas_native_writer_gate import harness
from atlas_native_writer_identity import expected_image
from atlas_native_document_lease import BASE,VLO,VHI,VOWNER,ACK,ACKLO,ACKHI,ACKOWNER,POLLO,POLHI,FREEZE,LOW,HIGHWORD,MARK
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE
from atlas_edit_app import editor_image

def drive(m,entry,returns,limit=500000):
 if entry is not None:m.pc=m.labels[entry][1]
 for n in range(limit):
  for name in returns:
   page,pc=m.labels[name]
   if m.pc==pc and (page is None or m.sel==page):return name,n
  m.step(m.rom[m.pc+(8192*m.sel if m.pc>=24576 else 0)]);m.steps+=1
 raise AssertionError(('timeout',entry,m.pc,m.sel))
def edit(m,key):
 m.ram[24]+=1;m.ram[25]=key;z,n=drive(m,'SHELL_APP_KEY',('SHELL_APP_KEY_DONE','DOS2R_LOADER_TRAP','FAIL'));assert z=='SHELL_APP_KEY_DONE' and m.ram[2804]==1
 z,r=drive(m,'SHELL_APP_RENDER_OK',('KEY_POLL','DOS2R_LOADER_TRAP','FAIL'));assert z=='KEY_POLL';return n,r
def snapshot(m,expected=None):
 original=m.data_sel;ret,n=drive(m,'WRITER_GATE_ENTRY',('DOC_LEASE_WAIT','WRITER_GATE_DONE','WRITER_GATE_STOP','FAIL'))
 assert ret=='DOC_LEASE_WAIT',(ret,n,m.ram[MARK],m.sel,m.ram[3760]);assert m.sel==5 and m.data_sel==original
 assert m.ram[FREEZE]==1 and m.ram[MARK]==1 and m.ram[GATE_BUSY]==10 and m.ram[3740]==m.ram[3610]==m.ram[VOWNER]
 version=m.ram[LOW]+(m.ram[HIGHWORD]<<16);assert version==m.ram[VLO]+(m.ram[VHI]<<16) and version!=0
 assert m.ram[3741:3743]==m.ram[LOW:HIGHWORD+1] and m.ram[3743]==m.ram[2805] and m.ram[3744]==m.ram[2806]
 nchar=m.ram[3739];data=struct.pack('<512H',*m.ram[5500:6012]);assert nchar<=1024 and all(b==0 for b in data[nchar:]);assert expected is None or data[:nchar]==expected,(data[:nchar],expected)
 return version,data,n

def ack(m,version):m.ram[ACKLO]=version&65535;m.ram[ACKHI]=version>>16;m.ram[ACKOWNER]=m.ram[3610];m.ram[ACK]=1

def scrubbed(m):
 assert not any(m.ram[5500:6012]) and not any(m.ram[x] for x in (FREEZE,LOW,HIGHWORD,*range(MARK,3756),ACK,ACKLO,ACKHI,ACKOWNER,POLLO,POLHI))
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--mutation',choices=('drop-carry','drop-ack-version','early-return','drop-scrub-readback','drop-revoke'));a=p.parse_args()
 opts=dict(**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,file_app_dispatch_candidate=True,file_app_dispatch_banked_candidate=True,file_app_save_candidate=True,file_app_stream_candidate=True,file_app_status_candidate=True,writer_identity_candidate=True)
 src=profile_source(a.font,True);base,_,bl,bb,_=build_rom(src,**opts);assert hashlib.sha256(base).hexdigest()==BASE
 if a.mutation:
  import atlas_native_document_lease as module
  from atlas_dos_metadata import branch_equal,clear,label
  original=module.transform
  def changed(*args):
   h,c,p5,p6=original(*args)
   def once(s,x,y):assert s.count(x)==1,(a.mutation,x,s.count(x));return s.replace(x,y,1)
   if a.mutation=='drop-carry':p5=once(p5,f'@{VHI}\nM=M+1\n','')
   if a.mutation=='drop-ack-version':p5=once(p5,branch_equal(ACKLO,LOW,module.FAIL),'')
   if a.mutation=='early-return':p5=once(p5,label('DOC_LEASE_WAIT'),label('DOC_LEASE_WAIT')+'@DOC_LEASE_RESUME\n0;JMP\n')
   if a.mutation=='drop-scrub-readback':p5=once(p5,label('DOC_LEASE_VERIFY_ZERO')+'@3751\nA=M\nD=M\n@'+module.TRAP+'\nD;JNE\n',label('DOC_LEASE_VERIFY_ZERO'))
   if a.mutation=='drop-revoke':c=once(c,label('DOC_LEASE_REVOKE_BLOCK')+clear(MARK,3610),label('DOC_LEASE_REVOKE_BLOCK'))
   return h,c,p5,p6
  module.transform=changed
 raw,_,l,b,_=build_rom(src,**opts,writer_capture_candidate=True);rom=struct.unpack('<90112H',raw);old=struct.unpack('<90112H',base)
 launch=lambda image=expected_image():harness(image,rom,l)
 m=launch();pinned=m.sel
 for key in b'Atlas16':edit(m,key)
 version,data,n=snapshot(m,b'Atlas16');assert version==1
 # Run a number of wait iterations after already queuing a new keyboard
 # event. No scheduler or VM can edit staging while the gate is active.
 work=m.ram[5500:6012][:];state=m.banks[208+m.ram[2806]][:];m.ram[24]+=1;m.ram[25]=90
 for _ in range(1200):
  assert m.sel==5 and m.pc>=l['DOC_LEASE_WAIT'][1] and m.pc<l['DOC_LEASE_ACK'][1];m.step(m.rom[m.pc+8192*m.sel])
 assert m.ram[5500:6012]==work and m.banks[208+m.ram[2806]]==state and m.ram[MARK]==1
 ack(m,version);ret,release=drive(m,None,('WRITER_GATE_DONE','WRITER_GATE_STOP','FAIL'));assert ret=='WRITER_GATE_DONE' and m.d==1 and m.sel==pinned
 scrubbed(m);assert not any(m.ram[x] for x in (GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE)) and m.ram[VLO]==1
 edit(m,33);v,_,n2=snapshot(m,b'Atlas16!');assert v==2;ack(m,v);z,_=drive(m,None,('WRITER_GATE_DONE','WRITER_GATE_STOP','FAIL'));assert z=='WRITER_GATE_DONE';scrubbed(m)
 print('PASS native two actual committed Writer captures',version,v,'first-cold',n,'release',release,'second-cold',n2,flush=True)
 # Actual owner teardown must retire the version before a later owner.
 ret,_=drive(m,'SHELL_APP_RESTORE',('DOS_OWNER_AFTER_RESTORE','WRITER_GATE_STOP','FAIL'));assert ret=='DOS_OWNER_AFTER_RESTORE' and m.ram[3610]==0 and not any(m.ram[x] for x in (VLO,VHI,VOWNER));scrubbed(m)
 # Relaunch under the next actual owner; the same version value is
 # now in a different owner namespace, never a capability for owner 8.
 image=expected_image();m.ram[20]=2;m.ram[44]=12;m.ram[131]=len(image);m.ram[9664]=1;m.ram[93]=10;m.ram[94:99]=struct.unpack('<5H',b'WRITER.ATX');m.ram[4096:6144]=struct.unpack('<2048H',image.ljust(4096,b'\0'))
 z,_=drive(m,'SHELL_APP_BEGIN',('SHELL_APP_STARTED','SHELL_APP_ERROR','DOS2R_LOADER_TRAP','FAIL'));assert z=='SHELL_APP_STARTED' and m.ram[3610]==9 and m.ram[2804]==1,(z,m.ram[3610],m.ram[2804])
 m.ram[3527]=9;m.ram[3529]=1;m.ram[3521]=2;m.ram[3254]=1;m.ram[3341]=1
 z,_=drive(m,'SHELL_APP_RENDER_OK',('KEY_POLL','DOS2R_LOADER_TRAP'));assert z=='KEY_POLL'
 v,_,_=snapshot(m,b'');assert v==1 and m.ram[VOWNER]==9;ack(m,v);z,_=drive(m,None,('WRITER_GATE_DONE','WRITER_GATE_STOP','FAIL'));assert z=='WRITER_GATE_DONE';scrubbed(m)
 print('PASS real owner revoke retires version; new owner 9 version 1',flush=True)
 # Actual cold boot epilogue owns initialization; not a new grant.
 m=launch();fields=(FREEZE,LOW,HIGHWORD,*range(MARK,3756),VLO,VHI,VOWNER,ACK,ACKLO,ACKHI,ACKOWNER,POLLO,POLHI)
 for addr in fields:m.ram[addr]=65535
 z,_=drive(m,'DOC_LEASE_COLD_INIT',('DOS1D_COLD_DONE',));assert z=='DOS1D_COLD_DONE' and not any(m.ram[x] for x in fields)
 print('PASS native cold-init lease metadata zeroed',flush=True)
 # Nonwrapping carry and exhaustion, using fixture initial high water.
 m=launch();m.ram[VOWNER]=m.ram[3610];m.ram[VLO]=0xffff
 v,_,_=snapshot(m,b'');assert v==0x10000;ack(m,v);z,_=drive(m,None,('WRITER_GATE_DONE','WRITER_GATE_STOP','FAIL'));assert z=='WRITER_GATE_DONE';scrubbed(m)
 m=launch();m.ram[VOWNER]=m.ram[3610];m.ram[VLO]=m.ram[VHI]=0xffff
 z,_=drive(m,'WRITER_GATE_ENTRY',('DOC_LEASE_WAIT','WRITER_GATE_DONE','WRITER_GATE_STOP','FAIL'));assert z=='WRITER_GATE_STOP' and m.ram[VLO]==m.ram[VHI]==0xffff and m.ram[MARK]==0
 print('PASS native version carry and exhaustion',flush=True)
 # Wrong but valid named app never manufactures a lease/version.
 m=launch(editor_image(writer=True,seeded=True));z,_=drive(m,'WRITER_GATE_ENTRY',('DOC_LEASE_WAIT','WRITER_GATE_DONE','WRITER_GATE_STOP','FAIL'));assert z=='WRITER_GATE_DONE' and m.d==0 and not m.ram[MARK] and not m.ram[VLO]
 print('PASS valid but wrong executable denied before capture',flush=True)
 for fault in ('ack-owner','ack-version','ack-status','phase','mode','source-version','timeout'):
  m=launch();edit(m,65);v,_,_=snapshot(m,b'A')
  if fault=='timeout':m.ram[POLLO]=65535;m.ram[POLHI]=255
  else:
   ack(m,v)
   if fault=='ack-owner':m.ram[ACKOWNER]^=1
   if fault=='ack-version':m.ram[ACKLO]^=1
   if fault=='ack-status':m.ram[ACK]=2
   if fault=='phase':m.ram[155]=13
   if fault=='mode':m.ram[2805]=2
   if fault=='source-version':m.ram[LOW]^=1
  z,n=drive(m,None,('WRITER_GATE_DONE','WRITER_GATE_STOP','FAIL'));assert z=='WRITER_GATE_STOP',(fault,z,n);scrubbed(m);assert m.ram[GATE_BUSY]==10 and m.ram[VLO]==1
  print('PASS bounded deny and scrub',fault,n,flush=True)
 # Corrupt a word after the clear loop, before independent native readback.
 m=launch();edit(m,65);v,_,_=snapshot(m,b'A');ack(m,v)
 z,_=drive(m,None,('DOC_LEASE_VERIFY_ZERO','WRITER_GATE_STOP','FAIL'));assert z=='DOC_LEASE_VERIFY_ZERO'
 m.ram[5500]=1;z,_=drive(m,None,('WRITER_GATE_STOP','WRITER_GATE_DONE','FAIL'));assert z=='WRITER_GATE_STOP' and m.ram[MARK]==0 and m.ram[FREEZE]==1
 print('PASS scrub readback mismatch fail-stops without ready marker',flush=True)
 # Actual attempt to abandon a live slot cannot return to normal owner path.
 m=launch();v,_,_=snapshot(m,b'');z,_=drive(m,'DOS_OWNER_REVOKE',('DOS_OWNER_AFTER_RESTORE','WRITER_GATE_STOP','FAIL'));assert z=='WRITER_GATE_STOP' and m.ram[MARK]==0 and m.ram[3610]==0 and m.ram[FREEZE]==1 and m.ram[VLO]==v
 print('PASS live owner revoke withdraws marker/owner and fail-stops; no blind overwrite',flush=True)
 # Exact paired normal event paths compared after actual START/owner issue.
 x=harness(expected_image(),old,bl);y=launch()
 for key in (65,66,8,10,67,68):assert edit(x,key)==edit(y,key) and x.banks==y.banks
 print('PASS six ordinary key/render pairs with identical retirements','candidate',hashlib.sha256(raw).hexdigest(),'common',b['common_linked_words'],'page5',b['page5_words'],'page6',b['page6_words'],flush=True)
if __name__=='__main__':main()
