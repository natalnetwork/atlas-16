"""One real native app event -> trusted C BEGIN/CHUNK/COMMIT/RELEASE."""
import argparse,hashlib,struct,json,tempfile
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build as build_rom
from test_atlas_dos_scene_bank import OPTS
from test_atlas_atx3_file_begin_dispatch import candidate
from test_atlas_atx3_file_begin_transport import compile_core,app_start
from test_atlas_dos_write_gate import Linked
from test_atlas_file_hps_bulk_native import NativePeer,BASE
from test_atlas_file_hps_bulk_link import load_bulk,OK,WAIT,NEEDS,RESOLVED,PROPOSED,CLEAR
from test_atlas_file_rpc import ROOT,decode,BEGIN,CHUNK,COMMIT,RELEASE,md
from atlas_app import encode,TEXT
from atlasfs import update_copy

def saveapp(payload,name,flags=0,bad_digest=False):
 env=struct.pack('<HHI16s32s',1,flags,len(payload),name,md(b'wrong') if bad_digest else md(payload))+payload
 data=env.ljust((len(env)+1)//2*2,b'\0');words=struct.unpack('<%dH'%(len(data)//2),data)
 key=[(18,35)]
 for i,w in enumerate(words):key.extend([(1,i),(1,w),(20,0)])
 key += [(1,0),(1,len(env)),(18,44),(1,4),(1,0xffff),(20,0),(18,39),(21,0)]
 return encode([(18,32),(14,2+len(key))]+key+[(18,35),(18,39),(21,0)],TEXT,0,65535,256,2000)

def builds(font,red=False):
 old,l,b=candidate(font,banked=True);assert hashlib.sha256(old).hexdigest()=='deb67adf97f3e08e9388392d8a6e19e97ac54eb57dbda13c9553e194fad68f74'
 if red:return old,l,b
 src=profile_source(font,True)
 raw,_,l,b,_=build_rom(src,**OPTS,file_scene_banked_candidate=True,file_app_begin_candidate=True,file_app_dispatch_candidate=True,file_app_dispatch_banked_candidate=True,file_app_save_candidate=True)
 return raw,l,b

def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--case');p.add_argument('--red',action='store_true');p.add_argument('--stream-regression',action='store_true');p.add_argument('--status-regression',action='store_true');a=p.parse_args()
 if a.status_regression:
  from test_atlas_atx3_file_status import builds as build_status
  raw,l,b=build_status(a.font,a.red)
 elif a.stream_regression:
  from test_atlas_atx3_file_stream import builds as build_stream
  raw,l,b=build_stream(a.font,a.red)
 else:raw,l,b=builds(a.font,a.red)
 out={}
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);rom=d/'rom';rom.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
  lib=load_bulk(d/'lib.so')
  args=dict(entry='DOS1D_APP_BOUNDARY',return_='KEY_POLL',read='APP_READ',commit='APP_COMMIT',timer='TIMER_ISR',kernel='KERNEL_START',kernel_return='CONSOLE_STEP',
   call='SHELL_APP_RENDER_OK',done='DOS2K_DONE',trap='DOS2K_TRAP',page='DOS2K_PAGE',ret='DOS2K_RETURN_WRITE',crc='DOS2K_REQUEST_CRC',txpc='DOS2K_TRANSPORT',replycrc='DOS2K_CRC_INIT',semantic='DOS2K_RESPONSE_SEMANTIC',
   soft_req='DOS2L_REQUEST_SOFT',soft_reply='DOS2L_REPLY_SOFT',hw_start='DOS2L_CRC_DRIVER',hw_end='DOS2L_CRC_END',irqpc='DOS2L_CRC_PUSHED',pending='DOS2O_PENDING',resume='DOS2O_RESUME',pendwrite='DOS2O_PENDING_WRITE',
   app_first='SHELL_APP_BEGIN',app_loaded='SHELL_APP_LOADED',app_started='SHELL_APP_STARTED',app_render='SHELL_APP_RENDER',app_key='SHELL_APP_KEY',app_key_done='SHELL_APP_KEY_DONE',
   app_reply='DOS2X_REPLY_BODY',app_restore='SHELL_APP_RESTORE',app_toggle='SHELL_APP_TOGGLE',native_call='DOS2K_CALL',echo_start='DOS2W_ECHO_BEGIN',echo_end='DOS2W_ECHO_END',
   app_trap='DOS2W_TRAP',typed_trap='DOS2U_TRAP',loader_trap='DOS2R_LOADER_TRAP',owner_trap='DOS_OWNER_STOP',app_error='SHELL_APP_ERROR',x_restore='DOS2X_RESTORE_WRITE',
   y_echo_start='DOS2Y_ECHO_BEGIN' if not a.red else 'DOS2W_ECHO_BEGIN',y_echo_end='DOS2Y_ECHO_END' if not a.red else 'DOS2W_ECHO_END')
  cmd=compile_core(a.iverilog_root.resolve(),d/'rtl',True,True)+[f'+rom={rom}']+[f'+{k.rstrip("_")}={l[v][1]}' for k,v in args.items()]
  for case in ('odd','max','empty','hash-fault','replace','corrupt-commit'):
   if a.case and a.case!=case:continue
   name=b'OLD.TXT' if case=='replace' else b'SAVE.BIN';flags=int(case=='replace')
   payload=b'' if case=='empty' else bytes((i*37+3)&255 for i in range(456)) if case=='max' else b'xyz'
   digest=md(b'wrong') if case=='hash-fault' else md(payload)
   link=Linked(cmd);c=NativePeer(lib,d/case,link,True)
   try:
    app_start(c,saveapp(payload,name,flags,case=='hash-fault'));print('actual START+owner proof and C bind',case,flush=True)
    assert link.op(46,c.epoch,0)['data']==1
    assert link.op(47)['data']==1
    base=link.op(10,3617);link.op(48);q=link.op(40,1000000,1)
    ops=[BEGIN]+([CHUNK] if payload else [])+[COMMIT,RELEASE];rows=[];tx=0;committed=False
    for op in ops:
     assert q['req'] and q['result']==0,(case,op,q)
     r=link.op(40,1000000,2);assert r['result']==4 and link.read(3659)==1
     kw=dict(name=name,flags=flags,offset=len(payload),payload=digest) if op==BEGIN else dict(txid=tx,payload=payload) if op==CHUNK else dict(txid=tx)
     expected=c.packet(op,**kw);c.capture_words=[];c.reply_words=[]
     link.op(31,1)
     if case=='corrupt-commit' and op==COMMIT:c.bus.alter=lambda reg,val:val^1 if reg==BASE+8 else val
     assert c.pump()==OK
     link.op(31,0);c.bus.alter=None
     assert len(c.capture_words)==141 and struct.pack('<141I',*c.capture_words)==expected,(op,len(c.capture_words),[(i,a,b) for i,(a,b) in enumerate(zip(struct.pack('<141I',*c.capture_words),expected)) if a!=b][:30])
     reply=struct.pack('<31I',*c.reply_words);result=decode(reply)
     rows.append({'op':op,'code':result['code'],'outcome':result['outcome'],'tx':result['txid'],'got':result['got'],'wire':hashlib.sha256(expected+reply).hexdigest()})
     if op==BEGIN:assert result['code']=='OK' and result['state']==1;tx=result['txid'];assert tx
     elif op==CHUNK:assert result['code']=='OK' and result['got']==len(payload)
     elif op==COMMIT:
      if case=='hash-fault':assert result['outcome']=='UNCHANGED' and result['code']=='DIGEST_MISMATCH'
      else:assert result['outcome']=='COMMITTED';committed=True
     elif op==RELEASE:assert result['code']=='OK' and result['state']==0
     q=link.op(40,1000000,int(op!=RELEASE and not (case=='corrupt-commit' and op==COMMIT)))
     if case=='corrupt-commit' and op==COMMIT:
      assert q['result']==3 and q['data']==0xdead and q['fenced'] and link.read(3659)==3
      assert not q['req'] and link.read(3616)==0
      break
    current=c.store.read()
    assert current.image==(update_copy(c.old.image,{name.decode():payload},replace=bool(flags)) if committed else c.old.image)
    assert c.store.read_retained(c.old.receipt)==c.old
    if case!='corrupt-commit':
     assert q['data']!=0xdead and q['result']==1 and q['state']==0 and link.read(3659)==0 and link.read(3640)==0 and link.read(3616)==0
     assert link.read(3680)==1 and link.read(3683)==(1 if committed else 2)
     if committed:
      gen=sum(link.read(3684+i)<<(16*i) for i in range(4));sectors=link.read(3688)|(link.read(3689)<<16)
      assert (gen,sectors)==(current.receipt.generation,current.receipt.sectors)
      assert struct.pack('<16H',*(link.read(3690+i) for i in range(16))).hex()==current.receipt.sha256
     assert not any(link.read(x) for x in range(4992,5248)) and link.op(21)['data']==1
     assert c.finish()==OK and c.j.snapshot()['phase']==CLEAR
    else:
     assert c.finish()==NEEDS and c.recover()==(OK,PROPOSED,current.receipt) and c.finish()==OK
    out[case]={'frames':len(rows),'rows':rows,'committed':committed,'generation':current.receipt.generation,'image_sha':current.receipt.sha256,'retires':q['retires']-base['retires']}
    print('PASS DOS2y',case,out[case],flush=True)
   finally:c.close()
 if a.report:a.report.write_text(json.dumps(dict(rom_sha=hashlib.sha256(raw).hexdigest(),budget=b,cases=out),indent=2)+'\n')
if __name__=='__main__':main()
