"""One real synchronous CPU: executable -> native grant -> BEGIN -> C peer.

Actual initial app file bytes and immutable mount metadata proof are
fixture inputs, as is the coherent host offer from actual C bind.
No fixture writes typed descriptor, boot/epoch, ARM or app heap.
"""
import argparse,hashlib,struct,json,tempfile,subprocess
from pathlib import Path
from test_atlas_atx3_file_begin_dispatch import candidate
from test_atlas_atx3_file_begin import app
from test_atlas_dos_write_gate import Linked
from test_atlas_file_hps_bulk_native import NativePeer,BASE
from test_atlas_file_hps_bulk_link import load_bulk,OK,WAIT,FAULT,NEEDS,CLEAR
from test_atlas_file_rpc import ROOT,decode,BEGIN,md
from test_atlas_dos_metadata import header
from test_atlas_dos_snapshot import record
from atlasfs import parse_image
BSTATE=3659;BTX=3668;BTOTAL=3670;BNAME=3672;BLOCAL=3680;BCODE=3681

def compile_core(iv,exe,banked=False,save=False,stream=False,grant=False,h_half=2,witness_labels=None):
 lib=iv/'lib/x86_64-linux-gnu/ivl'
 files=['hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv',
  'atlas_file_transport.sv','atlas_file_guest_mmio.sv','atlas_ne2000_cdc_mailbox.sv','atlas_file_bulk_mover.sv',
  'atlas_file_hps_bulk_bridge.sv','atlas_file_hps_bulk_mmio.sv','atlas_file_wait_gate.sv','timer.sv','atlas_irq_controller.sv',
  'experimental/atlas_reflected_file_crc.sv','atlas_file_grant_echo.sv','atlas_file_grant_hps.sv','atlas_file_authenticated_mmio.sv','atlas_file_native_scope.sv','tb_atlas_app_begin_transport.sv']
 top='tb_atlas_app_begin_transport'
 witness_args=[]
 if witness_labels:
  roles={'W_ECHO_BEGIN':'DOS2W_ECHO_BEGIN','W_ECHO_END':'DOS2W_ECHO_END','W_Y_ECHO_BEGIN':'DOS2Y_ECHO_BEGIN','W_Y_ECHO_END':'DOS2Y_ECHO_END','W_PENDING_PC':'DOS2O_PENDING'}
  witness_args=[f'-P{top}.APP_NATIVE_WITNESS=1',*[f'-P{top}.{k}={witness_labels[v][1]}' for k,v in roles.items()]]
 subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s',top,
  *[f'-P{top}.{k}=1' for k in ('CRC_PRESENT','BULK_PRESENT','ASYNC_PRESENT','DISPATCH_PRESENT')],f'-P{top}.APP_BANKED={int(banked)}',f'-P{top}.APP_SAVE={int(save)}',f'-P{top}.APP_STREAM={int(stream)}',f'-P{top}.APP_HPS_GRANT={int(grant)}',f'-P{top}.H_HALF={h_half}',*witness_args,
  '-o',str(exe),*[str(ROOT/'Hardware'/n) for n in files]],check=True)
 return [str(iv/'bin/vvp'),'-M',str(lib),str(exe)]

def app_prepare(c,exe):
 a=c.link_native
 assert c.finish()==OK
 es=parse_image(c.old.image).entries
 a.op(15,len(es),7,1|(3<<8))
 for i,w in enumerate(header(c.old.image)):a.op(16,i,w)
 for i,e in enumerate(es):
  for j,w in enumerate(record(e,i)):a.op(17,i*16+j,w)
 for i,w in enumerate(struct.unpack('<%dH'%(len(exe)//2),exe)):a.op(44,i,w,len(exe))
 assert a.op(45)['data']==1 # actual loader, START, owner issuance
 a.op(18);assert a.op(19,10000000)['data']==1 # actual render then immutable record proof
 assert a.read(3610)==7 and a.read(3527)==7 and a.read(3254)==1
def app_start(c,exe):
 app_prepare(c,exe);c.bind() # actual C supervisor admission and AFSB ARM
 a=c.link_native
 assert a.read(3616)==0 and a.read(3659)==0

def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--case');p.add_argument('--banked',action='store_true');p.add_argument('--save-regression',action='store_true');p.add_argument('--stream-regression',action='store_true');p.add_argument('--status-regression',action='store_true');a=p.parse_args()
 if a.status_regression:
  from test_atlas_atx3_file_status import builds
  a.banked=True;raw,l,b=builds(a.font)
 elif a.stream_regression:
  from test_atlas_atx3_file_stream import builds
  a.banked=True;raw,l,b=builds(a.font)
 elif a.save_regression:
  from test_atlas_atx3_file_save import builds
  a.banked=True;raw,l,b=builds(a.font)
 else:raw,l,b=candidate(a.font,banked=a.banked)
 out={}
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);rom=d/'rom';rom.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
  lib=load_bulk(d/'lib.so')
  args=dict(entry='DOS1D_APP_BOUNDARY',return_='KEY_POLL',read='APP_READ',commit='APP_COMMIT',timer='TIMER_ISR',kernel='KERNEL_START',kernel_return='CONSOLE_STEP',
   call='SHELL_APP_RENDER_OK',done='DOS2K_DONE',trap='DOS2K_TRAP',page='DOS2K_PAGE',ret='DOS2K_RETURN_WRITE',crc='DOS2K_REQUEST_CRC',txpc='DOS2K_TRANSPORT',replycrc='DOS2K_CRC_INIT',semantic='DOS2K_RESPONSE_SEMANTIC',
   soft_req='DOS2L_REQUEST_SOFT',soft_reply='DOS2L_REPLY_SOFT',hw_start='DOS2L_CRC_DRIVER',hw_end='DOS2L_CRC_END',irqpc='DOS2L_CRC_PUSHED',pending='DOS2O_PENDING',resume='DOS2O_RESUME',pendwrite='DOS2O_PENDING_WRITE',
   app_first='SHELL_APP_BEGIN',app_loaded='SHELL_APP_LOADED',app_started='SHELL_APP_STARTED',app_render='SHELL_APP_RENDER',app_key='SHELL_APP_KEY',app_key_done='SHELL_APP_KEY_DONE',
   app_reply='DOS2W_REPLY',app_restore='SHELL_APP_RESTORE',app_toggle='SHELL_APP_TOGGLE',native_call='DOS2K_CALL',echo_start='DOS2W_ECHO_BEGIN',echo_end='DOS2W_ECHO_END',app_trap='DOS2W_TRAP',typed_trap='DOS2U_TRAP',loader_trap='DOS2R_LOADER_TRAP',owner_trap='DOS_OWNER_STOP',app_error='SHELL_APP_ERROR')
  if a.banked:args['x_restore']='DOS2X_RESTORE_WRITE'
  cmd=compile_core(a.iverilog_root.resolve(),d/'rtl',a.banked)+[f'+rom={rom}']+[f'+{k.rstrip("_")}={l[v][1]}' for k,v in args.items()]
  for case in ('normal','exists','replace','absent','foreign-owner','foreign-lease','foreign-boot','echo-loss','descriptor-fault','revoke-during-echo','corrupt-reply','receipt-fault','exit-blocked','toggle-blocked'):
   if a.case and a.case!=case:continue
   name=b'OLD.TXT' if case in ('exists','replace') else b'APP.BIN';flags=int(case=='replace');content=bytes(range(256))*2+b'xyz'
   env=struct.pack('<HHI16s32s',1,flags,len(content),name,md(content))
   link=Linked(cmd);c=NativePeer(lib,d/case,link,True)
   try:
    app_start(c,app(env));print('actual START+owner proof and C bind',case,flush=True)
    if case!='absent':
     fault={'foreign-owner':1,'foreign-lease':2,'foreign-boot':3,'echo-loss':4,'descriptor-fault':5,'revoke-during-echo':6,'receipt-fault':7}.get(case,0)
     q=link.op(46,c.epoch,fault)
     assert q['data']==int(fault not in (1,2,3)),(case,q)
    assert link.op(47)['data']==1
    base=link.op(10,3617);link.op(48);q=link.op(40,1000000,1)
    if case in ('absent','foreign-owner','foreign-lease','foreign-boot'):
     assert not q['req'] and q['writes']==base['writes'] and q['cmds']==base['cmds'] and q['result']==0
     assert link.read(3640)==3 and link.read(BSTATE)==0 and link.read(3616)==0
     assert c.pump()==WAIT and c.finish()==OK and c.store.read()==c.old
     out[case]={'retires':q['retires']-base['retires'],'host_requests':0}
    elif case in ('echo-loss','descriptor-fault','revoke-during-echo'):
     assert not q['req'] and q['writes']==base['writes'] and q['cmds']==base['cmds'] and q['result']==0 and q['data']==0xdead
     assert link.read(3616)==0 and link.read(BSTATE)==0 and not any(link.read(x) for x in range(3618,3624))
     assert c.store.read()==c.old
     out[case]={'retires':q['retires']-base['retires'],'host_requests':0,'trapped':True,'host_finish':c.finish()}
    else:
     assert q['req'] and q['result']==0 and q['writes']-base['writes']==282,q
     r=link.op(40,1000000,2);assert r['result']==4 and link.read(BSTATE)==1
     link.op(31,1)
     if case=='corrupt-reply':
      c.bus.alter=lambda reg,val:val^1 if reg==BASE+8 else val
     assert c.pump()==OK
     link.op(31,0);c.bus.alter=None
     expected=c.packet(BEGIN,name=name,flags=flags,offset=len(content),payload=md(content))
     assert len(c.capture_words)==141 and struct.pack('<141I',*c.capture_words)==expected
     rr=link.op(40,1000000,0)
     assert c.store.read()==c.old
     if case=='corrupt-reply':
      assert rr['result']==3 and rr['data']==0xdead and rr['fenced'] and link.read(BSTATE)==3
      assert not any(link.read(4380+i) for i in range(62)) and link.read(3616)==0
      out[case]={'result':3,'writes':rr['writes'],'retires':rr['retires']-base['retires']}
     elif case=='receipt-fault':
      assert rr['result']==1 and rr['data']==0xdead and link.read(BSTATE)==3 and link.read(BLOCAL)==3
      out[case]={'result':1,'trapped':True,'host_requests':1,'retires':rr['retires']-base['retires']}
     else:
      assert rr['result']==1 and rr['data']!=0xdead and rr['state']==0
      reply=struct.pack('<62H',*(link.read(4380+i) for i in range(62)));assert reply==struct.pack('<31I',*c.reply_words)
      result=decode(reply)
      assert link.read(3616)==0 and link.read(3640)==0 and link.read(3653)==0 and link.read(BLOCAL)==1
      assert link.op(21)['data']==1
      if case=='exists':
       assert result['code']=='EXISTS' and link.read(BSTATE)==0 and link.read(BCODE)!=0
      else:
       assert result['code']=='OK' and link.read(BSTATE)==2 and link.read(BCODE)==0
       assert link.read(BTX)|(link.read(BTX+1)<<16)==result['txid']
       assert link.read(BTOTAL)|(link.read(BTOTAL+1)<<16)==len(content)
       assert struct.pack('<8H',*(link.read(BNAME+i) for i in range(8)))==name.ljust(16,b'\0')
      assert c.pump()==WAIT
      if case in ('exit-blocked','toggle-blocked'):assert link.op(49,int(case=='toggle-blocked'))['data']==1
      out[case]={'reply':result,'wire_sha':hashlib.sha256(expected+reply).hexdigest(),'retires':rr['retires']-base['retires'],'host_requests':1}
     # Test fixture only: independent host teardown/revoke, no native
     # ABORT/RELEASE claim (that full transaction lifecycle is next).
     fin=c.finish();assert fin in (OK,NEEDS);assert c.store.read()==c.old
     out[case]['host_finish']=fin
    print('PASS DOS2w',case,out[case],flush=True)
   finally:c.close()
 if a.report:a.report.write_text(json.dumps(dict(rom_sha=hashlib.sha256(raw).hexdigest(),budget=b,cases=out),default=str,indent=2)+'\n')
if __name__=='__main__':main()
