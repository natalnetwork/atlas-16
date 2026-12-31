"""Linked CRC fault tests with real C store and synthetic images."""
import argparse,concurrent.futures,hashlib,json,struct,tempfile
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build
from test_atlas_dos_reflected_crc import compile_fixture,compiler_host
from test_atlas_dos_write_gate import Linked,RESULT
from test_atlas_file_rpc import GenerationStore,build_image,md,BEGIN,COMMIT,decode
from test_atlas_file_store_arm import Native
from test_atlas_file_guest_mmio import IDLE
from test_atlas_file_journal import OK,PROPOSED,CLEAR
ARGS=dict(entry='DOS1D_APP_BOUNDARY',return_='KEY_POLL',read='APP_READ',commit='APP_COMMIT',timer='TIMER_ISR',
          call='DOS2K_CALL',done='DOS2K_DONE',trap='DOS2K_TRAP',page='DOS2K_PAGE',ret='DOS2K_RETURN_WRITE',
          crc='DOS2K_REQUEST_CRC',txpc='DOS2K_TRANSPORT',replycrc='DOS2K_CRC_INIT',semantic='DOS2K_RESPONSE_SEMANTIC',
          soft_req='DOS2L_REQUEST_SOFT',soft_reply='DOS2L_REPLY_SOFT',hw_start='DOS2L_CRC_DRIVER',hw_end='DOS2L_CRC_END',irqpc='DOS2L_CRC_PUSHED')

def case(name,fault,iv,vvp,rom,labels,host_exe,d):
    d.mkdir();exe=d/'rtl';compile_fixture(iv,exe,1,0,fault)
    root=d/'store-root';root.mkdir();(root/'journal').mkdir(mode=0o700)
    store=GenerationStore.initialize(root/'store',build_image({'OLD.TXT':b'a'}));old=store.read()
    host=Native([str(host_exe)],root,True);host.owner=7
    a=Linked([*vvp,str(exe),f'+rom={rom}']+[f'+{k.rstrip("_")}={labels[v][1]}' for k,v in ARGS.items()])
    try:
        a.owner(old,host.owner);host.bind(old.receipt,lease=1);assert a.arm(host.boot,host.lease,host.owner)['armed']
        a.ram(4095,0x1234);a.ram(4992,0xabcd)
        kw=dict(name=b'TEST.TXT',offset=0,payload=md(b''))
        expect=host.wire(BEGIN,**kw)
        def request(op,**kw):
            q=a.fill_typed(host,op,**kw);assert q['req'] and q['result']==0,('bounded-request-submitted',q)
            raw=a.capture(q)
            return q,raw
        def actual(q,raw):return host.raw(raw,ingress=host.ingress(boot=q['boot'],lease=q['lease'],owner=q['owner']))
        if name=='revoke-during-crc':
            a.prepare(host,BEGIN,**kw)
            r=a.op(1,10000,3);hc=a.hardware_counts()
            assert r['result']==0 and not r['req'] and 0<hc['words']<280,(r,hc)
            before=r;a.op(8,0);r=a.op(1,100000,3)
            assert r['data']==0xdead and r['result']==0 and not r['req'] and r['cmds']==before['cmds'] and r['writes']==before['writes'],('revoked-crc-trap',r)
            assert a.hardware_counts()['clean']==1 and store.read()==old
        elif name=='unverified-initial-idle':
            r=a.fill_typed(host,BEGIN,**kw)
            assert r['data']==0xdead and not r['req'] and r['result']==0 and r['writes']==0 and r['cmds']==0
            assert store.read()==old and a.hardware_counts()['words']==0 and a.hardware_counts()['controls']==1 and a.hardware_counts()['sessions']==0,('idle-before-start',a.hardware_counts())
        else:
            q,raw=request(BEGIN,**kw)
            if name=='request-crc-hardware-flip':
                assert raw[:-4]==expect[:-4] and raw[-4:]!=expect[-4:]
                r=actual(q,raw);assert decode(r)['code']=='BAD_FRAME'
                a.publish(r);rr,reply=a.drain_linked(3);assert rr['fenced'] and reply==bytes(124)
                a.assert_clean();assert store.read()==old
            else:
                assert raw==expect,('request-byte-exact',raw.hex(),expect.hex())
                ans=actual(q,raw);assert decode(ans)['code']=='OK'
                if name=='wire-crc-bit-flip':
                    b=bytearray(ans);b[-1]^=1;a.publish(b)
                    rr=a.op(1,1000000,2);reply=struct.pack('<62H',*(a.read(4380+i) for i in range(62)))
                    assert rr['result']==3 and rr['fenced'] and reply==bytes(124),('wire-crc-rejected',rr)
                    assert a.hardware_counts()['fallbacks']==1 and store.read()==old;a.assert_clean()
                else:
                    a.publish(ans);rr,reply=a.drain_linked();assert rr['state']==IDLE and reply==ans
                    a.assert_clean()
                    if name=='normal-exact':
                        assert a.hardware_counts()['words']==340 and store.read()==old
                    elif name=='bounded-busy-fallback':
                        hc=a.hardware_counts();assert hc['fallbacks']==2 and hc['words']==2 and hc['status_reads']>=128
                        assert store.read()==old
                    else:
                        assert name=='unverified-reply-idle-after-real-commit'
                        tx=decode(ans)['txid'];q,raw=request(COMMIT,txid=tx)
                        assert raw==host.wire(COMMIT,txid=tx)
                        ans=actual(q,raw);assert decode(ans)['outcome']=='COMMITTED'
                        a.publish(ans);r=a.op(1,1000000,2)
                        assert r['data']==0xdead and r['result']==0 and r['fenced'],('reply-idle-fail-stop',r)
                        after=store.read();assert after.receipt.generation==1
                        assert host.recover()==(OK,PROPOSED,after.receipt)
        # An external trusted drain, never a guest recovery permission.
        a.op(8,0);host.finish();assert host.state()['phase']==CLEAR
        assert store.read_retained(old.receipt)==old
        hc=a.hardware_counts();host.stop();a.close()
        return dict(case=name,hardware_counts=hc,final_generation=store.read().receipt.generation)
    finally:
        if a.p.poll() is None:a.p.kill()
        a.p.wait();host.abort()

def main():
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
    o=dict(profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True,cold_messages=True,file_gate_candidate=True,file_crc_candidate=True)
    raw,_,labels,_,_=build(profile_source(a.font,True),**o);iv=a.iverilog_root.resolve();vvp=[str(iv/'bin/vvp'),'-M',str(iv/'lib/x86_64-linux-gnu/ivl')]
    cases=[('request-crc-hardware-flip',4),('wire-crc-bit-flip',0),('unverified-initial-idle',5),('bounded-busy-fallback',6),('revoke-during-crc',0),('unverified-reply-idle-after-real-commit',7)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);rom=d/'rom';host=d/'host';compiler_host(host);rom.write_text(''.join(f'{x:04x}\n' for x in struct.unpack('<90112H',raw)))
        def one(pair):
            name,fault=pair;r=case(name,fault,iv,vvp,rom,labels,host,d/name);print('PASS',name,r['hardware_counts'],flush=True);return r
        r=[one(c) for c in cases]
    if a.report:a.report.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':main()
