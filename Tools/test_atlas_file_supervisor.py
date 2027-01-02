"""C supervisor -> real synchronous RTL mailbox -> native C durable store.

ctypes callbacks are only the direct-port Icarus and trusted-owner fixture.
No Python persistence callbacks, no physical bus, no actual media.
"""
import argparse,ctypes as C,errno,hashlib,json,os,shlex,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_file_store import load,Store
from test_atlas_file_journal import J,NEW,OPEN,CLEAR,RESOLVED,PENDING,PROPOSED,PRIOR,OTHER
from test_atlas_file_rpc import ROOT,Ingress,Rcp,rcp,pyr,req,decode,md,PHASE,BEGIN,CHUNK,STATUS,COMMIT,RELEASE,GenerationStore,build_image,parse_image
from test_atlas_file_transport import RTL,IDLE,FILL,QUEUED,CLAIMED,RESPONSE,READY,FENCED
from test_atlas_file_durable import Backend
from atlasfs import update_copy
SNAP,ARM,CLAIM,READ,RBEGIN,WRITE,PUBLISH,REVOKE=range(8)
OK,WAIT,DENIED,FAULT,NEEDS,RESTART,INVALID=range(7)
class Status(C.Structure):
    _fields_=[('tag',Ingress),('id',C.c_uint32),('cpu_words',C.c_uint16),('host_words',C.c_uint16),('word',C.c_uint16),
              ('phase',C.c_uint8),('armed',C.c_uint8),('request',C.c_uint8),('read_valid',C.c_uint8),('rejected',C.c_uint8),('quiescent',C.c_uint8)]
STEP=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint,C.POINTER(Ingress),C.c_uint32,C.c_uint16,C.POINTER(Status))
LIVE=C.CFUNCTYPE(C.c_int,C.c_void_p,C.POINTER(Ingress),C.POINTER(Rcp))
class Transport(C.Structure):
    _fields_=[('context',C.c_void_p),('step',STEP),('live',LIVE)]
def build(out):
    p=ROOT/'Software/tools'
    subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-pthread',*shlex.split(os.environ.get('ATLAS_SUP_CFLAGS','')),'-I'+str(p),
      *[str(p/x) for x in ('atlas_file_journal.c','atlas_file_rpc.c','atlas_file_durable.c','atlas_file_store.c')],
      os.environ.get('ATLAS_SUP_SOURCE',str(p/'atlas_file_supervisor.c')),'-lcrypto','-o',str(out)],check=True)
    l=load(out);v=C.c_void_p
    l.atlas_sup_create.argtypes=[v,C.POINTER(Backend),C.POINTER(Transport),C.c_uint32];l.atlas_sup_create.restype=v
    l.atlas_sup_destroy.argtypes=[v];l.atlas_sup_destroy.restype=None
    l.atlas_sup_bind.argtypes=[v,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint16)]
    l.atlas_sup_pump.argtypes=[v,C.c_uint64];l.atlas_sup_finish.argtypes=[v]
    l.atlas_sup_recover.argtypes=[v,C.POINTER(C.c_uint8),C.POINTER(Rcp)]
    for x in ('bind','pump','finish','recover'):getattr(l,'atlas_sup_'+x).restype=C.c_int
    return l
class Adapter:
    def __init__(self,rtl):
        self.rtl=rtl;self.witness=None;self.identity=None;self.enabled=True;self.fault=None;self.drain=True
        self.calls=[0]*8;self.errors=[];self.reads=bytearray();self.writes=bytearray()
        self.cb=STEP(self.step);self.lv=LIVE(self.live);self.transport=Transport(None,self.cb,self.lv)
    def live(self,_,g,r):
        return int(self.enabled and self.identity==(g.contents.boot,g.contents.lease,g.contents.owner) and self.witness==pyr(r.contents))
    def step(self,_,act,g,id,w,out):
        try:
            self.calls[act]+=1
            if act==SNAP:r=self.rtl.op(10)
            elif act==ARM:
                q=g.contents;r=self.rtl.arm(q.boot,q.lease,q.owner)
            elif act==REVOKE:r=self.revoke()
            else:
                q=g.contents
                if act==CLAIM:
                    self.rtl.op(4,q.boot,q.lease,id);r=self.rtl.op(5,1)
                elif act==READ:r=self.rtl.op(6)
                elif act==RBEGIN:r=self.rtl.op(5,2)
                elif act==WRITE:r=self.rtl.op(7,w)
                elif act==PUBLISH:r=self.rtl.op(5,3)
                else:raise ValueError(act)
            # Direct-port synchronous fixture has no asynchronous pending
            # command; physical transport must independently establish this.
            s=Status(Ingress(r['boot'],r['lease'],r['owner']),r['id'],r['cwords'],r['hwords'],r['hdata'],
                     r['state'],r['armed'],r['req'],r['hvalid'],r['hrej'],int(self.drain and not r['armed'] and r['state'] in (IDLE,FENCED)))
            if act==READ and s.read_valid:self.reads.extend(struct.pack('<H',s.word))
            if act==WRITE and not s.rejected:self.writes.extend(struct.pack('<H',w))
            if self.fault:
                rc=self.fault(self,act,s)
                if rc is not None:return rc
            out[0]=s;return 0
        except Exception as e:self.errors.append(e);return -1
    def revoke(self):return self.rtl.op(8)
    def allow(self,g,r):self.identity=(g.boot,g.lease,g.owner);self.witness=r;self.enabled=True
class Scenario:
    def __init__(self,l,root,rtl,hook=None,adapter=Adapter,files=None):
        root.mkdir();(root/'journal').mkdir(mode=0o700);self.store=GenerationStore.initialize(root/'store',build_image({'OLD.TXT':b'a'} if files is None else files));self.old=self.store.read()
        self.root=root;self.j=J(l,root/'journal',NEW);self.b=Store(l,root/'store',hook=hook);assert self.b.code==0
        self.a=adapter(rtl);self.l=l;self.s=l.atlas_sup_create(self.j.h,C.byref(self.b.backend),C.byref(self.a.transport),10000);assert self.s
        self.boot=self.j.snapshot()['boot'];self.g=Ingress(self.boot,1,7);self.epoch=0;self.t=0;self.frames=0;self.hash=hashlib.sha256()
    def bind(self,lease=1,r=None,*,witness=None):
        r=r or self.store.read().receipt;self.g=Ingress(self.boot,lease,7);self.a.allow(self.g,witness or r)
        e=C.c_uint32(0xdead);c=C.c_uint16(0xffff)
        x=self.l.atlas_sup_bind(self.s,C.byref(self.g),C.byref(rcp(r)),self.t,C.byref(e),C.byref(c))
        if x==OK:self.epoch=e.value;assert self.epoch
        else:assert e.value==0
        return x,c.value
    def pump(self,now=None):
        self.t=self.t+1 if now is None else now
        return self.l.atlas_sup_pump(self.s,self.t)
    def finish(self):return self.l.atlas_sup_finish(self.s)
    def packet(self,op,**kw):return req(op,**({'boot':self.boot,'epoch':self.epoch,'owner':7}|kw))
    def exchange(self,op,**kw):
        raw=self.packet(op,**kw);self.a.reads.clear();self.a.writes.clear();q=self.a.rtl.fill(raw)
        assert q['req'];assert self.pump()==OK
        assert bytes(self.a.reads)==raw
        assert self.pump()==WAIT # fully published, no re-claim or replay
        got=b''.join(struct.pack('<H',self.a.rtl.op(3)['cdata']) for _ in range(62));assert got==self.a.writes
        assert self.a.rtl.op(1,3)['state']==IDLE
        self.frames+=1;self.hash.update(raw+got)
        reply=decode(got)
        assert (reply['op'],reply['boot'],reply['epoch'],reply['owner'])==(raw[5],*struct.unpack_from('<QIH',raw,8))
        return reply
    def recover(self):
        k=C.c_uint8();r=Rcp();x=self.l.atlas_sup_recover(self.s,C.byref(k),C.byref(r))
        return x,k.value,pyr(r) if r.sectors else None
    def restart(self):
        # Clean supervisor teardown here is deliberate: it revokes but
        # must not erase the still-unacknowledged journal evidence.
        self.l.atlas_sup_destroy(self.s);self.j.close()
        self.j=J(self.l,self.root/'journal',OPEN);assert self.j.code==0
        self.s=self.l.atlas_sup_create(self.j.h,C.byref(self.b.backend),C.byref(self.a.transport),10000);assert self.s
        self.boot=self.j.snapshot()['boot'];self.t=0;self.epoch=0
    def close(self):
        self.l.atlas_sup_destroy(self.s);self.b.close();self.j.close()
        assert not self.a.errors,self.a.errors
        self.a.rtl.close()
def main():
    p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--font',type=Path);p.add_argument('--case');a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';out=d/'lib.so';exe=d/'rtl'
        l=build(out)
        subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_file_transport_cosim','-o',str(exe),str(ROOT/'Hardware/atlas_file_transport.sv'),str(ROOT/'Hardware/tb_atlas_file_transport_cosim.sv')],check=True)
        cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)]
        results={}
        def run(name,fn,hook=None):
            if a.case and a.case!=name:return
            c=Scenario(l,d/name,RTL(cmd),hook=hook)
            try:
                fn(c)
                results[name]=dict(frames=c.frames,wire_sha256=c.hash.hexdigest(),commands=c.a.calls,rtl_strobes=c.a.rtl.count,final_generation=c.store.read().receipt.generation,final_image_sha256=c.store.read().receipt.sha256)
                print('PASS',name,results[name],flush=True)
            finally:c.close()
        def normal(c):
            assert c.bind()[0]==DENIED # no startup drain
            assert c.finish()==OK
            assert c.bind(1)[0]==OK
            data=bytes(range(256))*2+b'xyz'
            t=c.exchange(BEGIN,name=b'LINK.BIN',offset=len(data),payload=md(data))['txid'];assert t
            for i in range(0,len(data),512):assert c.exchange(CHUNK,txid=t,offset=i,payload=data[i:i+512])['got']==min(i+512,len(data))
            r=c.exchange(COMMIT,txid=t);assert r['outcome']=='COMMITTED'
            assert c.exchange(COMMIT,txid=t)==r
            assert c.exchange(RELEASE,txid=t)['code']=='OK'
            assert c.j.snapshot()['phase']==RESOLVED
            assert c.bind(2)[0]==DENIED # RELEASE did not drop trusted lease
            assert c.finish()==OK and c.j.snapshot()['phase']==CLEAR
            assert c.store.read_retained(c.old.receipt)==c.old
            assert {e.name:e.data for e in parse_image(c.store.read().image).entries}=={'OLD.TXT':b'a','LINK.BIN':data}
            assert c.store.read().image==update_copy(c.old.image,{'LINK.BIN':data})
            assert c.bind(1)[0]==DENIED # old lease cannot be replayed
            assert c.bind(2,r=c.old.receipt)[0]==DENIED # old mounted receipt
            assert c.bind(3)[0]==OK
            assert c.finish()==OK
        run('exact_write_rebind',normal)
        def admitted(c):
            assert c.finish()==OK and c.bind()[0]==OK
        def start(c):
            admitted(c)
            t=c.exchange(BEGIN,name=b'NEXT.TXT',offset=1,payload=md(b'x'))['txid'];assert t
            assert c.exchange(CHUNK,txid=t,payload=b'x')['got']==1
            return t
        def partial(c):
            t=start(c)
            c.a.reads.clear();c.a.rtl.fill(c.packet(COMMIT,txid=t))
            def cut(a,act,s):
                if act==READ and s.host_words==100:
                    assert a.rtl.op(1,4)['state']==FENCED
                    return -1
            c.a.fault=cut;assert c.pump()==FAULT;c.a.fault=None
            assert len(c.a.reads)==200 and c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR
            assert c.pump()==FAULT and c.finish()==OK and c.bind(2)[0]==OK
            assert c.finish()==OK
        run('partial_commit_never_dispatched',partial)
        def lost_publish(c):
            t=start(c)
            c.a.rtl.fill(c.packet(COMMIT,txid=t))
            seen=[]
            def cut(a,act,s):
                if act==PUBLISH:
                    assert s.phase==READY;seen.append(s.id)
                    return -1 # accepted command; caller lost its result
            c.a.fault=cut;assert c.pump()==FAULT;c.a.fault=None
            assert len(seen)==1 and c.a.rtl.op(3)['crej']
            committed=c.store.read();assert committed.receipt.generation==1
            assert c.j.snapshot()['phase']==RESOLVED
            assert c.pump()==FAULT and c.recover()[0]==DENIED
            c.a.drain=False
            assert c.finish()==FAULT and c.j.snapshot()['phase']==RESOLVED
            c.a.drain=True
            assert c.finish()==NEEDS
            assert c.recover()==(OK,PROPOSED,committed.receipt)
            assert c.finish()==OK and c.j.snapshot()['phase']==CLEAR
            assert c.store.read()==committed and c.store.read_retained(c.old.receipt)==c.old
        run('lost_publish_explicit_recovery',lost_publish)
        def no_ack(c):
            t=start(c);c.a.rtl.fill(c.packet(COMMIT,txid=t))
            assert c.pump()==OK and c.a.rtl.op(10)['state']==READY
            assert c.j.snapshot()['phase']==RESOLVED
            current=c.store.read();assert current.receipt.generation==1
            assert c.finish()==NEEDS # no guest ACK, retained result
            assert c.a.rtl.op(3)['crej']
            assert c.recover()==(OK,PROPOSED,current.receipt)
            assert c.finish()==OK and c.store.read()==current
        run('unacknowledged_publish_shutdown',no_ack)
        def restart(c):
            t=start(c);assert c.exchange(COMMIT,txid=t)['outcome']=='COMMITTED'
            committed=c.store.read();assert c.j.snapshot()['phase']==RESOLVED
            c.restart();assert c.boot==2 and c.bind()[0]==DENIED
            assert c.finish()==NEEDS # startup resolved evidence still needs an independent observation
            assert c.recover()==(OK,PROPOSED,committed.receipt)
            assert c.finish()==OK and c.bind()[0]==OK
            assert c.finish()==OK and c.store.read()==committed
        run('restart_retains_resolved_evidence',restart)
        def owner_loss(c):
            t=start(c);c.a.rtl.fill(c.packet(COMMIT,txid=t))
            def cut(a,act,s):
                if act==READ and s.host_words==282:a.enabled=False
            c.a.fault=cut;assert c.pump()==FAULT;c.a.fault=None
            assert c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR
            assert c.finish()==OK
        run('owner_loss_after_capture_before_save',owner_loss)
        owner_during_save=[]
        def lost_in_save(_,kind,phase,lba,attempt):
            if kind==0 and phase==PHASE['pointer-replaced'] and owner_during_save:
                owner_during_save[0].enabled=False
            return 0
        def owner_loss_save(c):
            t=start(c);owner_during_save.append(c.a);c.a.rtl.fill(c.packet(COMMIT,txid=t))
            count=c.a.calls[RBEGIN]
            assert c.pump()==FAULT and c.a.calls[RBEGIN]==count
            current=c.store.read();assert current.receipt.generation==1
            assert c.j.snapshot()['phase']==RESOLVED and c.finish()==NEEDS
            assert c.recover()==(OK,PROPOSED,current.receipt)
            assert c.finish()==OK and c.store.read()==current
        run('owner_loss_while_real_save',owner_loss_save,lost_in_save)
        def owner_loss_publish(c):
            t=start(c);c.a.rtl.fill(c.packet(COMMIT,txid=t))
            def cut(a,act,s):
                if act==PUBLISH:a.enabled=False
            c.a.fault=cut;assert c.pump()==FAULT;c.a.fault=None
            assert c.a.rtl.op(3)['crej'] and c.j.snapshot()['phase']==RESOLVED
            current=c.store.read();assert current.receipt.generation==1 and c.finish()==NEEDS
            assert c.recover()==(OK,PROPOSED,current.receipt) and c.finish()==OK
        run('owner_loss_while_publish',owner_loss_publish)
        def wrong_tags(c):
            t=start(c);c.a.rtl.fill(c.packet(COMMIT,txid=t))
            def cut(a,act,s):
                if act==READ and s.host_words==282:s.tag.lease+=1
            c.a.fault=cut;assert c.pump()==FAULT;c.a.fault=None
            assert c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR
            assert c.finish()==OK
        run('wrong_captured_lease',wrong_tags)
        def count(c):
            t=start(c);c.a.rtl.fill(c.packet(COMMIT,txid=t))
            def cut(a,act,s):
                if act==READ and s.host_words==282:s.host_words=281
            c.a.fault=cut;assert c.pump()==FAULT;c.a.fault=None
            assert c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR
            assert c.finish()==OK
        run('wrong_capture_count',count)
        def bad_drain(c):
            c.a.drain=False
            assert c.finish()==FAULT and c.bind()[0]==DENIED
            c.a.drain=True
            # Revoke succeeds but the independent readback is ambiguous.
            def cut(a,act,s):
                if act==SNAP:s.quiescent=0
            c.a.fault=cut;assert c.finish()==FAULT and c.bind()[0]==DENIED
            c.a.fault=None;assert c.finish()==OK
            assert c.bind(1,witness=c.old.receipt)[0]==OK
            assert c.finish()==OK
        run('unproved_startup_drain',bad_drain)
        def clock(c):
            admitted(c);assert c.pump(10)==WAIT
            assert c.pump(9)==FAULT;assert c.finish()==OK
            c.t=11;assert c.bind(2)[0]==OK
            assert c.pump(10011)==WAIT and c.pump(10012)==FAULT
            assert c.finish()==OK and c.store.read()==c.old
        run('clock_rollback_and_idle_expiry',clock)
        def stale_packet(c):
            admitted(c)
            assert c.exchange(BEGIN,name=b'NO.TXT',offset=0,payload=md(b''),owner=8)['code']=='STALE_GRANT'
            assert c.exchange(BEGIN,name=b'NO.TXT',offset=0,payload=md(b''),epoch=c.epoch+1)['code']=='STALE_GRANT'
            assert c.store.read()==c.old and c.j.snapshot()['phase']==CLEAR
            assert c.finish()==OK
        run('packet_echo_not_authority',stale_packet)
        def failed_arm(c):
            assert c.finish()==OK
            def cut(a,act,s):
                if act==ARM:return -1
            c.a.fault=cut;assert c.bind()[0]==FAULT;c.a.fault=None
            assert not c.a.rtl.op(10)['armed'] and c.finish()==OK
            assert c.bind(1)[0]==DENIED and c.bind(2)[0]==OK
            assert c.finish()==OK
        run('ambiguous_arm_consumes_lease',failed_arm)
        # Pending intent on actual cutover failure (including actual
        # injected I/O after pointer replacement), no automatic replay.
        for place,classification in [('pointer-commit',PRIOR),('pointer-replaced',PROPOSED)]:
            hit=[]
            def hook(_,kind,phase,lba,attempt):
                if kind==0 and phase==PHASE[place] and not hit:
                    hit.append(place);return errno.EIO
                return 0
            def unknown(c):
                t=start(c);r=c.exchange(COMMIT,txid=t)
                assert hit==[place] and r['outcome']=='UNKNOWN' and c.j.snapshot()['phase']==PENDING
                assert c.exchange(COMMIT,txid=t)==r and hit==[place]
                current=c.store.read()
                assert current.receipt.generation==(classification==PROPOSED)
                assert c.finish()==NEEDS and c.recover()==(OK,classification,current.receipt)
                assert c.finish() in (OK,RESTART)
                assert c.j.snapshot()['phase']==CLEAR and c.store.read()==current
                assert c.store.read_retained(c.old.receipt)==c.old
            run('real_unknown_'+place,unknown,hook)
        hit=[]
        def hook_other(_,kind,phase,lba,attempt):
            if kind==0 and phase==PHASE['pointer-replaced'] and not hit:
                hit.append(True);return errno.EIO
            return 0
        def other(c):
            t=start(c);assert c.exchange(COMMIT,txid=t)['outcome']=='UNKNOWN'
            current=c.store.read();assert current.receipt.generation==1
            changed=c.store.update(current.receipt,{'OTHER.TXT':b'z'})
            assert c.store.read().receipt.generation==2
            assert c.finish()==NEEDS and c.recover()[0:2]==(NEEDS,OTHER)
            assert c.j.snapshot()['phase']==PENDING and c.finish()==NEEDS
            assert c.bind(2)[0]==DENIED
        run('other_generation_fenced',other,hook_other)
        if a.font and (not a.case or a.case=='linked_native_cpu'):
            # Exact DOS2l banked CPU model/ROM. Only the original fixture
            # establishes the initial native-owner proof and host control.
            from package_atlas_dir_glob import profile_source
            from atlas_dos_native_check import build as build_rom
            from test_atlas_dos_reflected_crc import compile_fixture
            from test_atlas_dos_write_gate import Linked
            raw,_,labels,_,_=build_rom(profile_source(a.font,True),profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True,cold_messages=True,file_gate_candidate=True,file_crc_candidate=True)
            assert hashlib.sha256(raw).hexdigest()=='c3915219108eee29bf831f2c77fd5f8112ba5251b6f1596c2419cb53eb38adad'
            rom=d/'rom';rom.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
            lex=d/'linked';compile_fixture(iv,lex,1,0,0)
            args=dict(entry='DOS1D_APP_BOUNDARY',return_='KEY_POLL',read='APP_READ',commit='APP_COMMIT',timer='TIMER_ISR',
              call='DOS2K_CALL',done='DOS2K_DONE',trap='DOS2K_TRAP',page='DOS2K_PAGE',ret='DOS2K_RETURN_WRITE',crc='DOS2K_REQUEST_CRC',
              txpc='DOS2K_TRANSPORT',replycrc='DOS2K_CRC_INIT',semantic='DOS2K_RESPONSE_SEMANTIC',
              soft_req='DOS2L_REQUEST_SOFT',soft_reply='DOS2L_REPLY_SOFT',hw_start='DOS2L_CRC_DRIVER',hw_end='DOS2L_CRC_END',irqpc='DOS2L_CRC_PUSHED')
            class LA(Adapter):
                def revoke(self):return self.rtl.op(8,16)
            link=Linked([*cmd[:-1],str(lex),f'+rom={rom}']+[f'+{k.rstrip("_")}={labels[v][1]}' for k,v in args.items()])
            c=Scenario(l,d/'linked_native_cpu',link,adapter=LA)
            rows=[]
            try:
                assert c.finish()==OK
                owner_result=link.owner(c.old,7)
                assert c.bind()[0]==OK
                link.ram(4095,0x1234);link.ram(4992,0xabcd);link.op(20)
                def exchange(op,**kw):
                    c.a.reads.clear();c.a.writes.clear()
                    base=link.op(10,3617);q=link.fill_typed(c,op,**kw)
                    assert q['req'] and q['result']==0
                    assert c.pump()==OK
                    assert bytes(c.a.reads)==c.packet(op,**kw)
                    assert c.pump()==WAIT
                    rr,reply=link.drain_linked();link.assert_clean();assert reply==c.a.writes and rr['state']==IDLE
                    assert c.pump()==WAIT
                    c.frames+=1;c.hash.update(bytes(c.a.reads)+reply)
                    rows.append(dict(op=op,payload=len(kw.get('payload',b'')),build_retires=q['retires']-base['retires'],verify_retires=rr['retires']-q['retires'],total_retires=rr['retires']-base['retires'],sim_clocks=rr['clocks']-base['clocks']))
                    return decode(reply)
                data=bytes(range(256))*2+b'xyz'
                t=exchange(BEGIN,name=b'LINK.BIN',offset=len(data),payload=md(data))['txid'];assert t
                for pos in range(0,len(data),512):assert exchange(CHUNK,txid=t,offset=pos,payload=data[pos:pos+512])['got']==min(pos+512,len(data))
                reply=exchange(COMMIT,txid=t);assert reply['outcome']=='COMMITTED'
                assert exchange(COMMIT,txid=t)==reply
                assert exchange(RELEASE,txid=t)['code']=='OK'
                assert c.j.snapshot()['phase']==RESOLVED and c.finish()==OK and c.j.snapshot()['phase']==CLEAR
                expected={'OLD.TXT':b'a','LINK.BIN':data}
                assert {e.name:e.data for e in parse_image(c.store.read().image).entries}==expected
                assert c.store.read_retained(c.old.receipt)==c.old
                last=link.op(10,3617);assert link.op(23)['data']==1
                results['linked_native_cpu']=dict(frames=c.frames,wire_sha256=c.hash.hexdigest(),commands=c.a.calls,rtl_strobes=link.ops,
                  final_generation=c.store.read().receipt.generation,final_image_sha256=c.store.read().receipt.sha256,actual_retires=last['retires'],actual_sim_clocks=last['clocks'],
                  owner_publication_retires=owner_result['retires'],native_puts=last['writes'],native_fetches=last['fetches'],native_reads=last['reads'],hardware_counts=link.hardware_counts(),rows=rows)
                if 'exact_write_rebind' in results:
                    assert results['exact_write_rebind']['wire_sha256']==c.hash.hexdigest()
                    assert results['exact_write_rebind']['final_image_sha256']==c.store.read().receipt.sha256
                print('PASS linked_native_cpu',results['linked_native_cpu'],flush=True)
            finally:c.close()
        if a.case:assert a.case in results,a.case
        if a.report:a.report.write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()
