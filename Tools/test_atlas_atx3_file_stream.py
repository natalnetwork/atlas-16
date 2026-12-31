"""Actual app key events: native BEGIN, multiple CHUNK, explicit COMMIT/ABORT and automatic release."""
import argparse,hashlib,struct,json,tempfile,errno
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import OPTS
from test_atlas_atx3_file_save import builds as prior
from test_atlas_atx3_file_begin_transport import compile_core,app_start
from test_atlas_dos_write_gate import Linked
from test_atlas_file_hps_bulk_native import NativePeer,BASE
from test_atlas_file_hps_bulk_link import load_bulk,OK,WAIT,NEEDS,PROPOSED,CLEAR
from test_atlas_file_rpc import ROOT,decode,BEGIN,CHUNK,COMMIT,ABORT,RELEASE,md,PHASE,CODE
from atlas_app import encode,TEXT
from atlasfs import update_copy

BASE_ROM='df29473fdc95da9e69c75ef833a98f202d7a6e6b572ef14625c265ef34e30b25'
BPOS,BEND=3707,3709

def streamapp(name,content,chunks,extra=False,status_expectations=None):
    code=[(18,32),(14,0)];query_fail=[]
    def emit(data,service,key):
        code.extend([(18,33),(1,key),(11,0),(14,0)])
        skip=len(code)-1
        for field,want in (status_expectations or {}).get(key,()):
            code.extend([(1,field),(18,46),(1,want),(11,0),(14,0)]);query_fail.append(len(code)-1)
        code.append((18,35))
        data2=data.ljust((len(data)+1)//2*2,b'\0')
        words=struct.unpack('<%dH'%(len(data2)//2),data2)
        # Repeated words use native loop, not a fixture heap injection.
        i=0
        while i<len(words):
            j=i+1
            while j<len(words) and words[j]==words[i]:j+=1
            if j-i>=4:
                code.extend([(1,i),(16,0)])
                loop=len(code)
                code.extend([(15,0),(1,words[i]),(20,0),(15,0),(1,1),(5,0),(3,0),(16,0),(1,j),(11,0),(14,loop)])
            else:
                for k in range(i,j):code.extend([(1,k),(1,words[k]),(20,0)])
            i=j
        code.extend([(1,0),(1,len(data)),(18,service),(1,0),(1,0xffff),(20,0),(18,39),(21,0)])
        code[skip]=(14,len(code))
    emit(struct.pack('<HHI16s32s',1,0,len(content),name,md(content)),43,65)
    for i,chunk in enumerate(chunks):emit(struct.pack('<H',2)+chunk,45,66+i)
    emit(struct.pack('<H',4),45,68)
    emit(struct.pack('<H',5),45,69)
    if status_expectations and 70 in status_expectations:emit(struct.pack('<H',6),45,70)
    if extra:
        emit(struct.pack('<H',6),45,70)
        emit(struct.pack('<H',2),45,71)
        emit(struct.pack('<H',4)+b'x',45,72)
    code[1]=(14,len(code))
    code.extend([(18,35),(18,39),(21,0)])
    if query_fail:
        target=len(code);code.extend([(2,0),(21,0)]) # underflow: no committed event on mismatch
        for i in query_fail:code[i]=(14,target)
    return encode(code,TEXT,0,65535,256,5000)

def builds(font,red=False):
    old,l,b=prior(font);assert hashlib.sha256(old).hexdigest()==BASE_ROM
    if red:return old,l,b
    raw,_,l,b,_=build_rom(profile_source(font,True),**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,file_app_dispatch_candidate=True,file_app_dispatch_banked_candidate=True,file_app_save_candidate=True,file_app_stream_candidate=True)
    return raw,l,b

def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--case');p.add_argument('--red',action='store_true');p.add_argument('--status-regression',action='store_true');p.add_argument('--status-baseline',action='store_true');p.add_argument('--hps-grant',action='store_true');p.add_argument('--h-half',type=int,default=2);p.add_argument('--native-witness',action='store_true');p.add_argument('--hps-service',action='store_true');p.add_argument('--release-gate-proof',action='store_true');p.add_argument('--managed-service',action='store_true');p.add_argument('--admin-client',action='store_true');a=p.parse_args()
 if a.admin_client:
  assert a.case=='two-chunks' and a.managed_service
 if a.managed_service:
  a.hps_service=True
  assert a.case in ('two-chunks','corrupt-commit')
 if a.release_gate_proof:assert a.hps_service and a.case=='corrupt-commit'
 if a.hps_service:
  a.hps_grant=a.native_witness=True
  assert a.case in ('two-chunks','maximum','abort','corrupt-commit','corrupt-release','after-release','grant-stop-between','mount-loss-after-commit'), 'service test cases without legacy store injection'
 assert not a.native_witness or a.hps_grant
 if a.status_regression or a.status_baseline or a.hps_grant:
  from test_atlas_atx3_file_status import builds as build_status
  if a.status_regression:assert a.case in ('after-release','blocked-write','read-timeout')
  raw,l,b=build_status(a.font,a.red)
 else:raw,l,b=builds(a.font,a.red)
 out={}
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);rom=d/'rom';rom.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
  if a.hps_service:
   from test_atlas_file_hps_service import ServiceNativePeer,ManagedServiceNativePeer,load_service
   peer=ManagedServiceNativePeer if a.managed_service else ServiceNativePeer;lib=load_service(d/'lib.so')
   if a.admin_client:
    from test_atlas_file_admin_client import load as load_admin,compile_afsm,AFSMServiceNativePeer
    lib=load_admin(d/'admin.so');admin_cmd=compile_afsm(a.iverilog_root.resolve(),d/'admin-rtl')
    peer=lambda l,r,n,live,**opts: AFSMServiceNativePeer(l,r,n,live,admin_cmd)
  elif a.hps_grant:
   from test_atlas_file_hps_grant_native import GrantNativePeer
   peer=GrantNativePeer;lib=load_bulk(d/'lib.so',[ROOT/'Software/tools/atlas_file_hps_grant.c'])
  else:peer=NativePeer;lib=load_bulk(d/'lib.so')
  args=dict(entry='DOS1D_APP_BOUNDARY',return_='KEY_POLL',read='APP_READ',commit='APP_COMMIT',timer='TIMER_ISR',kernel='KERNEL_START',kernel_return='CONSOLE_STEP',call='SHELL_APP_RENDER_OK',done='DOS2K_DONE',trap='DOS2K_TRAP',page='DOS2K_PAGE',ret='DOS2K_RETURN_WRITE',crc='DOS2K_REQUEST_CRC',txpc='DOS2K_TRANSPORT',replycrc='DOS2K_CRC_INIT',semantic='DOS2K_RESPONSE_SEMANTIC',
  soft_req='DOS2L_REQUEST_SOFT',soft_reply='DOS2L_REPLY_SOFT',hw_start='DOS2L_CRC_DRIVER',hw_end='DOS2L_CRC_END',irqpc='DOS2L_CRC_PUSHED',pending='DOS2O_PENDING',resume='DOS2O_RESUME',pendwrite='DOS2O_PENDING_WRITE',
  app_first='SHELL_APP_BEGIN',app_loaded='SHELL_APP_LOADED',app_started='SHELL_APP_STARTED',app_render='SHELL_APP_RENDER',app_key='SHELL_APP_KEY',app_key_done='SHELL_APP_KEY_DONE',app_reply='DOS2X_REPLY_BODY',app_restore='SHELL_APP_RESTORE',app_toggle='SHELL_APP_TOGGLE',native_call='DOS2K_CALL',echo_start='DOS2W_ECHO_BEGIN',echo_end='DOS2W_ECHO_END',app_trap='DOS2W_TRAP',typed_trap='DOS2U_TRAP',loader_trap='DOS2R_LOADER_TRAP',owner_trap='DOS_OWNER_STOP',app_error='SHELL_APP_ERROR',x_restore='DOS2X_RESTORE_WRITE',y_echo_start='DOS2Y_ECHO_BEGIN',y_echo_end='DOS2Y_ECHO_END')
  cmd=compile_core(a.iverilog_root.resolve(),d/'rtl',True,False,True,grant=a.hps_grant,h_half=a.h_half,witness_labels=l if a.native_witness else None)+[f'+rom={rom}']+[f'+{k.rstrip("_")}={l[v][1]}' for k,v in args.items()]
  for case in ('two-chunks','maximum','abort','early-commit','oversize','corrupt-chunk','corrupt-commit','corrupt-release','revoke-between','grant-stop-between','no-transaction','after-release','bad-command','blocked-write','blocked-read','write-timeout','read-timeout','carry-64k','mount-loss-after-commit'):
   if a.case and a.case!=case:continue
   if case=='mount-loss-after-commit' and not a.hps_service:continue
   if case=='carry-64k' and not a.case:continue # explicit slow integration test
   if case=='grant-stop-between' and not a.hps_grant:continue
   name=b'STREAM.BIN';chunks=(b'A'*257,b'B'*258) if case!='maximum' else (b'A'*510,b'B'*510)
   content=b''.join(chunks)
   if case=='carry-64k':
    chunks=(b'A'*510,b'B'*510);content=chunks[0]*129+chunks[1]
   if case=='oversize':content=content[:300]
   opts={};fault_attempts=[];commit_error=None
   if case in ('blocked-write','blocked-read'):
    opts[case.replace('-','_')]=(3,);commit_error=case.replace('-','_').upper()
   if case in ('write-timeout','read-timeout'):
    kind=2 if case=='write-timeout' else 1;phase=PHASE['image-write' if kind==2 else 'image-readback']
    def hook(_,k,p,lba,attempt):
     if (k,p,lba)==(kind,phase,3):fault_attempts.append(attempt);return errno.ETIMEDOUT
     return 0
    opts['hook']=hook;commit_error=case.replace('-','_').upper()
   expectations=None
   if a.status_regression:
    def fields(values):return tuple(enumerate(values))
    def active(pos):return fields((2,1,0,0,pos,0,515,0,0,0,0,0))
    if case=='after-release':terminal_fields=(0,1,0,1,515,0,515,0,65535,65535,0,0)
    else:
     phase,attempts,eno=(3,0,0) if case=='blocked-write' else (6,3,110)
     terminal_fields=(0,1,CODE[commit_error],2,515,0,515,0,3,0,phase|(attempts<<8),eno)
    expectations={65:fields((0,)*12),66:active(0),67:active(257),68:active(515),70:fields(terminal_fields)}
   link=Linked(cmd);c=peer(lib,d/case,link,True,**opts);rows=[];tx=0;pos=0;committed=False;terminal=None
   try:
    app_start(c,streamapp(name,content,chunks,case=='bad-command',expectations));print('actual START+owner proof and C bind',case,flush=True)
    assert (link.op(52) if a.hps_grant else link.op(46,c.epoch,0))['data']==1
    base=link.op(10,3617)
    def event(key,typ,ops,deny=False,corrupt=None,denied_state=2):
     nonlocal tx,pos,committed,terminal
     assert link.op(47,typ,key)['data']==1
     link.op(48);q=link.op(40,1000000,int(not deny))
     if deny:
      assert not q['req'] and q['data']!=0xdead and link.read(3659)==denied_state and link.read(3680)==2 and not link.read(3640),(case,q,link.read(3659),link.read(3680),link.read(3640))
      assert not link.read(3616) and link.read(3681)==46 and c.pump()==WAIT
      return
     for i,(op,payload) in enumerate(ops):
      assert q['req'] and q['result']==0,(case,op,q)
      r=link.op(40,1000000,2);assert r['result']==4 and link.read(3659)==1
      kw=dict(name=name,offset=len(content),payload=md(content)) if op==BEGIN else dict(txid=tx,offset=pos,payload=payload) if op==CHUNK else dict(txid=tx)
      expected=c.packet(op,**kw);c.capture_words=[];c.reply_words=[];link.op(31,1)
      if corrupt==op:c.bus.alter=lambda reg,val:val^1 if reg==BASE+8 else val
      if case=='mount-loss-after-commit' and op==COMMIT:
       from test_atlas_file_rpc import GenerationStore
       from test_atlas_file_hps_link import FAULT
       from test_atlas_file_journal import RESOLVED
       hit=[];publish_go=[]
       original=c.root/'store';detached=c.root/'detached'
       def loss(peer,kind,reg,value):
        if kind=='W' and reg==16 and peer.last_action==6:publish_go.append(value)
        if kind=='W' and reg==BASE and not hit:
         original.rename(detached);original.mkdir(mode=0o700);(original/'sentinel').write_bytes(b'untouched');hit.append(1)
       c.fault=loss;assert c.pump() in (FAULT,NEEDS);c.fault=None;link.op(31,0)
       assert hit and not publish_go and not link.op(52)['data']
       current=GenerationStore(detached).read()
       assert current.image==update_copy(c.old.image,{name.decode():content})
       assert c.j.snapshot()['phase']==RESOLVED
       assert list(original.iterdir())==[original/'sentinel'] and (original/'sentinel').read_bytes()==b'untouched'
       assert c.finish()==NEEDS and c.recover()[0]==NEEDS
       assert c.close_service()==NEEDS and c.service
       assert c.close_service(retain=1)==NEEDS and not c.service
       # Restore only our synthetic original root. A new service boot
       # explicitly requalifies it and compares retained exact receipt.
       (original/'sentinel').unlink();original.rmdir();detached.rename(original)
       from test_atlas_file_hps_service import ServiceNativePeer
       from test_atlas_file_journal import OPEN
       new_link=Linked(cmd);new=ServiceNativePeer(lib,c.root,new_link,True,create=OPEN)
       try:
        assert new.finish()==NEEDS and new.recover()==(OK,PROPOSED,current.receipt)
        from test_atlas_file_hps_link import DENIED
        assert new.recover()[0]==DENIED # no implicit release on replay
        assert new.finish()==OK and new.j.snapshot()['phase']==CLEAR
        assert new.store.read()==current and new.close_service()==OK
       finally:new.close()
       rows.append(dict(op=COMMIT,code='NO_REPLY_MOUNT_LOST',outcome='RECOVERED_PROPOSED',got=pos,wire='none'))
       committed=True
       return
      assert c.pump()==OK
      link.op(31,0);c.bus.alter=None
      assert struct.pack('<141I',*c.capture_words)==expected,(op,case)
      reply=struct.pack('<31I',*c.reply_words);result=decode(reply)
      rows.append(dict(op=op,code=result['code'],outcome=result['outcome'],got=result['got'],wire=hashlib.sha256(expected+reply).hexdigest()))
      if op==BEGIN:assert result['code']=='OK';tx=result['txid'];assert tx
      elif op==CHUNK:pos+=len(payload);assert result['code']=='OK' and result['got']==pos
      elif op==COMMIT:
       terminal=result
       if commit_error:
        assert result['outcome']=='UNCHANGED' and result['code']==commit_error and result['lba']==3 and result['affected']==name,result
       else:assert result['outcome']=='COMMITTED';committed=True
      elif op==ABORT:assert result['outcome']=='UNCHANGED' and result['code']=='ABORTED'
      elif op==RELEASE:assert result['state']==0 and result['code']=='OK'
      q=link.op(40,1000000,int(i+1<len(ops) and corrupt!=op))
      if corrupt==op:
       assert q['result']==3 and q['data']==0xdead and q['fenced'] and link.read(3659)==3 and not q['req']
       return
     assert q['data']!=0xdead and not link.read(3640) and not link.read(3616) and link.read(3680)==1
     assert link.read(3659)==(0 if ops[-1][0]==RELEASE else 2) and link.op(21)['data']==1
     if ops[-1][0] in (BEGIN,CHUNK):assert link.read(BPOS)|(link.read(BPOS+1)<<16)==pos
     assert c.pump()==WAIT
    if case=='no-transaction':event(68,6,[],deny=True,denied_state=0)
    event(65,2,[(BEGIN,b'')])
    if case in ('revoke-between','grant-stop-between'):
     pre=link.op(10,3617)
     if case=='grant-stop-between':
      link.op(50,18,1,15);link.op(32,32)
      assert not link.op(52)['data'] and not link.op(10,3617)['armed']
     else:link.op(8,0)
     assert link.op(47,6,66)['data']==1;link.op(48);q=link.op(40,1000000,1)
     assert not q['req'] and q['data']==0xdead and q['writes']==pre['writes'] and q['cmds']==pre['cmds']
     assert link.read(3659)==3 and link.read(3680)==3 and not link.read(3616) and not link.read(BPOS)
     assert c.store.read()==c.old;fin=c.finish()
     out[case]={'rows':rows,'committed':False,'retires':q['retires']-base['retires'],'host_finish':fin}
     if a.hps_grant:
      assert len([w for w in c.grant_writes if w[0]==16])==1 and not link.op(52)['data']
      out[case]['grant_go_count']=1;out[case]['grant_reads']=c.grant_reads
      if a.native_witness:out[case]['witness_checks']=link.op(53)['data'];assert out[case]['witness_checks']>1000
     if a.hps_service:assert c.close_service()==OK and not c.service
     print('PASS DOS2z',case,out[case],flush=True);continue
    if case=='early-commit':event(68,6,[],deny=True)
    if case=='bad-command':
     for key in (70,71,72):event(key,6,[],deny=True)
    event(66,6,[(CHUNK,chunks[0])],corrupt=CHUNK if case=='corrupt-chunk' else None)
    if case=='carry-64k':
     for i in range(128):
      event(66,6,[(CHUNK,chunks[0])])
      if (i+1)%16==0:print('stream cumulative bytes',pos,flush=True)
    if case=='corrupt-chunk':
     assert c.store.read()==c.old;assert c.finish() in (OK,NEEDS)
    else:
     if case=='oversize':event(67,6,[],deny=True)
     elif case not in ('abort','bad-command'):event(67,6,[(CHUNK,chunks[1])])
     if case in ('abort','oversize','bad-command'):event(69,6,[(ABORT,b''),(RELEASE,b'')])
     else:event(68,6,[(COMMIT,b''),(RELEASE,b'')],corrupt=COMMIT if case=='corrupt-commit' else RELEASE if case=='corrupt-release' else None)
     if case=='mount-loss-after-commit':
      out[case]={'rows':rows,'committed':True,'recovered':True,'publish_go_after_loss':0,'retires':link.op(10,3617)['retires']-base['retires']}
      print('PASS DOS2ah',case,out[case],flush=True);continue
     if a.status_regression:event(70,6,[],deny=True,denied_state=0)
     elif case=='after-release':event(68,6,[],deny=True,denied_state=0)
     current=c.store.read()
     if case not in ('corrupt-commit','corrupt-release'):
      assert link.read(3683)==(1 if committed else 2) and link.read(BEND)==link.read(BEND+1)==0
      assert not any(link.read(x) for x in range(4992,5248))
      assert link.read(BPOS)|(link.read(BPOS+1)<<16)==pos
      if committed:
       receipt=current.receipt
       assert sum(link.read(3684+i)<<(16*i) for i in range(4))==receipt.generation
       assert link.read(3688)|(link.read(3689)<<16)==receipt.sectors
       assert struct.pack('<16H',*(link.read(3690+i) for i in range(16))).hex()==receipt.sha256
     if commit_error:
      assert terminal and link.read(3681)==(46 if a.status_regression else CODE[commit_error])
      assert link.read(3720)|(link.read(3721)<<16)==terminal['lba']
      assert link.read(3722)==terminal['phase']|(terminal['attempts']<<8) and link.read(3723)==terminal['errno']
      assert struct.pack('<8H',*(link.read(3724+i) for i in range(8))).rstrip(b'\0')==name
      if 'timeout' in case:assert fault_attempts==[1,2,3],fault_attempts
     assert current.image==(update_copy(c.old.image,{name.decode():content}) if committed else c.old.image)
     assert c.store.read_retained(c.old.receipt)==c.old
     if case=='corrupt-commit':
      if a.hps_service:
       from test_atlas_file_hps_link import FAULT,DENIED
       c.grant_fault=lambda kind,reg,val:-1 if kind=='W' and reg==18 else None
       assert c.finish()==FAULT and c.recover()[0]==DENIED
       assert c.close_service(retain=1)==FAULT and c.service
       c.grant_fault=None
      assert c.finish()==NEEDS
      if a.release_gate_proof:assert c.l.atlas_file_hps_service_release_gate(c.service)==0
      if a.managed_service:
       import ctypes as C
       denied=C.c_void_p();assert c.l.atlas_file_hps_owner_prepare(c.service,7,C.byref(denied))==DENIED and not denied
      assert c.recover()==(OK,PROPOSED,current.receipt)
      if a.hps_service:assert c.recover()[0]==DENIED
      if a.release_gate_proof:assert c.l.atlas_file_hps_service_release_gate(c.service)==0
      if a.managed_service:assert c.l.atlas_file_hps_owner_prepare(c.service,7,C.byref(denied))==DENIED and not denied
      assert c.finish()==OK
      if a.release_gate_proof:assert c.l.atlas_file_hps_service_release_gate(c.service)==1;print("PASS release gate refused ambiguous and recovered-but-not-released journal, accepted only verified final drain",flush=True)
      if a.managed_service:
       assert c.l.atlas_file_hps_owner_prepare(c.service,7,C.byref(denied))==OK and denied
       assert c.l.atlas_file_hps_owner_cancel(C.byref(denied))==OK and not denied
       print("PASS managed owner refused pending / recovered-but-not-drained journal; fresh proposal only after final drain",flush=True)
     elif case=='corrupt-release':
      assert link.read(3683)==1 and link.read(3659)==3 and link.read(3680)==3
      fin=c.finish()
      if fin==NEEDS:assert c.recover()==(OK,PROPOSED,current.receipt) and c.finish()==OK
      else:assert fin==OK
      assert c.store.read()==current and c.j.snapshot()['phase']==CLEAR
     else:assert c.finish()==OK and c.j.snapshot()['phase']==CLEAR
    out[case]={'rows':rows,'committed':committed,'retires':link.op(10,3617)['retires']-base['retires'],'fault_attempts':fault_attempts,'terminal_diagnostics':{k:terminal[k] for k in ('code','outcome','lba','phase','attempts','errno')} if terminal else None}
    if a.hps_grant:
     assert len([w for w in c.grant_writes if w[0]==16])==1 and not link.op(52)['data']
     out[case]['grant_go_count']=1;out[case]['grant_reads']=c.grant_reads
     if a.native_witness:out[case]['witness_checks']=link.op(53)['data'];assert out[case]['witness_checks']>1000
    if a.hps_service:assert c.close_service()==OK and not c.service
    print('PASS DOS2z',case,out[case],flush=True)
   finally:c.close()
 if a.report:a.report.write_text(json.dumps(dict(rom_sha=hashlib.sha256(raw).hexdigest(),budget=b,cases=out),indent=2)+'\n')
if __name__=='__main__':main()
