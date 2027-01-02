"""Native dialog result to actual guarded OPEN route (synthetic store).
Default uses separate actual AFSB with a receiver model. The optional
continuous test uses the dialog CPU itself and actual retired AOW3.
Both have explicit synthetic authority; neither writes files or touches
physical hardware.
"""
import ctypes as C,struct,subprocess,zlib
from collections import deque
from pathlib import Path
from atlas_dialog_guarded_sim_fixture import GuardedChoice,P
from test_atlas_office_route import library
from test_atlas_office_open_route import bind,DispatchContext,DispatchIo,DISPATCH_OBS,REVOKE,HOT_PIN,Job
from test_atlas_file_supervisor import Scenario,OK,Transport
from test_atlas_file_transport import RTL,IDLE,FIELDS
from test_atlas_native_office_link_rtl import READ,WRITE,CODE_PROOF,Io,Lifetime,LIFE,LifeIo
from test_atlas_office_open_wire import Observed,Observe,Provider,request
from test_atlas_file_rpc import ROOT,Ingress,CODE,OUT

class OfferIo(C.Structure):
 _fields_=[("context",P),("read",READ),("write",WRITE)]

class SharedTransport(RTL):
 """Use the existing native dialog CPU's actual transport, no second CPU."""
 def __init__(self,w):self.w=w;self.count=0;self.last=None;self.history=deque(maxlen=12)
 def op(self,op,a=0,b=0,c=0,d=0):
    assert op in (0,4,5,6,7,8,10,14,15,16,17,19)
    values=self.w.op(op+40,a,b,c,d)
    fields=FIELDS+'scope event pc clocks checks version session freeze profile flags offset count total marker frozen exclusive scrubbed witness_id delivered_id aow irqs irq_returns'.split()
    assert len(values)==len(fields),values
    self.count+=1;self.last=dict(zip(fields,values));self.history.append((op,a,b,self.last.copy()));return self.last
 def close(self):pass # parent owns the same CPU process

class GuardedOpenJob(GuardedChoice):
 def __init__(self, directory, files, notice_cb, choice_cb, w, profile, image, state, owner, iv, continuous=False,aon1=False,offer_cdc=False,wrong_offer=False,offer_window=False,repeat_open=False):
    directory=Path(directory);build_dir=directory.with_name(directory.name+'-build');build_dir.mkdir()
    l=bind(library(build_dir,('atlas_office_open_wire.c','atlas_office_open_route.c',
        'atlas_native_office_selection.c','atlas_native_office_dialog_choice.c',
        'atlas_office_open_dispatch.c','atlas_file_mount_witness.c','atlas_native_office_open_witness_client.c')))
    libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';exe=build_dir/'afsb'
    self.continuous=continuous;self.aon1=aon1;self.offer_cdc=offer_cdc;self.wrong_offer=wrong_offer;self.offer_window=offer_window;self.repeat_open=repeat_open;self.epoch=1;self.completed=0;self.filename=None;assert not aon1 or continuous;
    if aon1:
        from atlas_native_office_open_actor_link import PIN
        self.pin_bytes=bytes.fromhex(PIN)
    else:self.pin_bytes=HOT_PIN
    self.client=None;self.errors=[];self.queries=[]
    if not continuous:subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s','tb_atlas_file_transport_cosim','-o',str(exe),str(hw/'atlas_file_transport.sv'),str(hw/'tb_atlas_file_transport_cosim.sv')],check=True)
    self.sc=Scenario(l,directory,SharedTransport(w) if continuous else RTL([str(iv/'bin/vvp'),'-M',str(libs),str(exe)]),files=files)
    assert self.sc.boot==1
    self.route=None;self.dispatch=None;self.wcpu=w;self.revokes=0;self.ready=False;self.observation=None;self.proof=None;self.job=0
    self.state=state;self.crc=zlib.crc32(state);self.total=len(state);self.profile=profile
    super().__init__(directory/'store',files,notice_cb,choice_cb,lib=l,existing=self.sc.store,boot=self.sc.boot)
    self.g=Ingress(self.sc.boot,1,owner);self.pin=(C.c_uint8*32).from_buffer_copy(self.pin_bytes)
    @Observe
    def obs(_,out):
        if self.observation is None:return -1
        out[0]=self.observation;return 0
    self.route_cb=obs;self.provider=Provider(None,obs)
    if continuous:
        @READ
        def read(_,off,out):
            try:out[0]=self.sc.a.rtl.op(16,off)['aow'];return 0
            except Exception as e:self.errors.append(e);return -1
        @WRITE
        def write(_,off,val):
            try:
                if off==2:self.queries.append(val)
                self.sc.a.rtl.op(17,off,val);return 0
            except Exception as e:self.errors.append(e);return -1
        @CODE_PROOF
        def code(_,p,pr,ep):return int(bytes(p[:32])==self.pin_bytes and pr==profile and ep==self.epoch and self.sc.a.enabled)
        self.io=Io(None,read,write,code)
        f=getattr(l,"atlas_office_open_witness_client_create_aon1_fixture" if aon1 else "atlas_office_open_witness_client_create_hot_fixture")
        from test_atlas_file_rpc import Rcp
        f.argtypes=[C.POINTER(Io),C.POINTER(Transport),C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32,C.c_uint8,C.c_uint];f.restype=P
        l.atlas_office_open_witness_client_provider.argtypes=[P,C.POINTER(Provider)];l.atlas_office_open_witness_client_provider.restype=C.c_int
        l.atlas_office_open_witness_client_destroy.argtypes=[P];l.atlas_office_open_witness_client_destroy.restype=None
        if self.repeat_open:
            @LIFE
            def life(_,out):
                try:
                    v=self.sc.a.rtl.op(19)['aow'];out[0]=Lifetime(1,(v>>1)&1,(v>>2)&1,(v>>3)&1,((v>>4)&1)&((v>>3)&1));return 0
                except Exception as e:self.errors.append(e);return -1
            self.life=LifeIo(None,life)
            f=l.atlas_office_open_witness_client_create_managed_aon1_fixture;f.argtypes=[C.POINTER(Io),C.POINTER(Transport),C.POINTER(LifeIo),C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32,C.c_uint8,C.c_uint];f.restype=P
            l.atlas_office_open_witness_client_rebind.argtypes=[P,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32];l.atlas_office_open_witness_client_rebind.restype=C.c_int
            self.client=f(C.byref(self.io),C.byref(self.sc.a.transport),C.byref(self.life),C.byref(self.g),C.byref(self.receipt),1,profile,128)
        else:self.client=f(C.byref(self.io),C.byref(self.sc.a.transport),C.byref(self.g),C.byref(self.receipt),1,profile,128)
        assert self.client
        self.provider=Provider();assert l.atlas_office_open_witness_client_provider(self.client,C.byref(self.provider))==0
    self.route=l.atlas_office_open_route_create(profile,self.pin,image,len(image),self.s,C.byref(self.provider));assert self.route
    assert l.atlas_office_open_route_attach(self.route,self.sc.s)==OK and self.sc.finish()==OK
    for name,args,ret in (
        ('atlas_office_open_dispatch_create'+('_aon1_fixture' if aon1 else ''),[P,P,C.POINTER(DispatchIo)],P),
        ('atlas_office_open_dispatch_resolve',[P,C.c_uint32,C.c_uint32],C.c_uint16),
        ('atlas_office_open_dispatch_launch',[P,C.c_uint32,C.c_uint32,C.POINTER(C.c_uint64)],C.c_uint16),
        ('atlas_office_open_dispatch_launch_offer_aon1_fixture',[P,C.c_uint32,C.c_uint32,C.POINTER(C.c_uint64),C.POINTER(DispatchContext)],C.c_uint16),
        ('atlas_office_open_dispatch_launch_window_aon1_fixture',[P,C.c_uint32,C.c_uint32,C.POINTER(OfferIo),C.c_uint,C.POINTER(C.c_uint64)],C.c_uint16),
        ('atlas_office_open_dispatch_destroy',[P],None),
        ('atlas_sup_withdraw',[P],C.c_int)):
        fn=getattr(l,name);fn.argtypes=args;fn.restype=ret
    @DISPATCH_OBS
    def observe(_,pin,out):
        if bytes(pin[:32])!=self.pin_bytes:return -1
        if not self.ready:return 0
        n=self.proof.notice;packed=n.owner+(n.profile<<16)+(n.mode<<24)+(n.bank<<32)+(n.save<<33)
        if self.wcpu.op(32,n.serial,self.proof.ticket,packed)[0]!=1:return -1
        if self.sc.a.transport.live(self.sc.a.transport.context,C.byref(self.g),C.byref(self.receipt))!=1:return -1
        if self.continuous and self.wcpu.op(62)[0]!=self.proof.version:return -1
        out[0]=self.proof;return 1
    @REVOKE
    def revoke(_):self.revokes+=1;l.atlas_sup_withdraw(self.sc.s)
    self.dispatch_io=DispatchIo(None,observe,revoke)
    self.dispatch=getattr(l,"atlas_office_open_dispatch_create"+("_aon1_fixture" if aon1 else ""))(self.c,self.route,C.byref(self.dispatch_io));assert self.dispatch
 def resolve(self,notice,ticket,expected,name=None):
    self.filename=name
    rc=self.l.atlas_office_open_dispatch_resolve(self.dispatch,notice.serial,ticket)
    assert rc==CODE[expected],(expected,rc)
    if expected=='OK':
        out=C.c_uint64(0xdead);assert self.l.atlas_office_open_dispatch_launch(self.dispatch,notice.serial,ticket,C.byref(out))==CODE['INCOMPLETE'] and out.value==0
    assert self.fs.read()==self.old
 def complete_job(self,notice,ticket):
    l=self.l;c=self.sc
    if notice.save:
        out=C.c_uint64(0xdead);assert l.atlas_office_open_dispatch_launch(self.dispatch,notice.serial,ticket,C.byref(out))==CODE['STALE_GRANT'] and not out.value
        assert self.fs.read()==self.old and not self.revokes;return
    # Separate synthetic grant after the actual native result/notice
    # cleanup. Independent cold receiver readiness below is fixture only.
    if self.completed:
        assert self.repeat_open and not c.a.enabled
        proposed=Ingress(self.sc.boot,self.g.lease+1,notice.owner)
        assert l.atlas_office_open_witness_client_rebind(self.client,C.byref(proposed),C.byref(self.receipt),self.epoch+1)==0
        self.g=proposed;self.epoch+=1
    c.g=self.g;c.a.allow(self.g,c.old.receipt)
    ep=C.c_uint32();why=C.c_uint16();assert l.atlas_sup_bind(c.s,C.byref(self.g),C.byref(self.receipt),c.t,C.byref(ep),C.byref(why))==OK
    assert ep.value==self.epoch
    version=self.wcpu.op(62)[0] if self.continuous else 7
    session=version if self.continuous else 5
    freeze=version if self.continuous else 6
    self.proof=DispatchContext(notice,ticket,self.g,self.receipt,ep.value,version,session,freeze,1,1,1,0,1)
    self.ready=True
    self.observation=Observed(self.g,self.receipt,self.pin,ep.value,7,0,0,5,6,self.total,60,self.profile,1,2,notice.bank,notice.bank,1,1,0,0)
    out=C.c_uint64()
    if self.offer_window:
        # Independently observed HPS expected identity, not staged values.
        c.a.rtl.op(15,ep.value)
        n=self.proof.notice;packed=n.owner+(n.profile<<16)+(n.mode<<24)+(n.bank<<32)+(n.save<<33)
        assert self.wcpu.op(64,n.boot,n.generation,self.proof.ingress.lease,self.proof.epoch)[0]==1
        assert self.wcpu.op(60,n.serial,ticket,packed,version)[0]==version
        bus_writes=[];bus_reads=[]
        @READ
        def read(_,reg,out):
            try:
                out[0]=self.wcpu.op(66,reg)[0];bus_reads.append((reg,out[0]));return 0
            except Exception as e:self.errors.append(e);return -1
        @WRITE
        def write(_,reg,val):
            try:
                bus_writes.append((reg,val));self.wcpu.op(67,reg,val^(1<<18) if self.wrong_offer and reg==8 else val);return 0
            except Exception as e:self.errors.append(e);return -1
        io=OfferIo(None,read,write)
        rc=l.atlas_office_open_dispatch_launch_window_aon1_fixture(self.dispatch,notice.serial,ticket,C.byref(io),128,C.byref(out))
        if self.wrong_offer:
            assert rc==CODE['STALE_GRANT'] and not out.value and self.revokes==1,(rc,self.errors,bus_reads,bus_writes)
            assert len(bus_writes)==12 and all(i<14 for i,v in bus_writes)
            self.job=(notice.serial<<32)|ticket
            z=Job();assert l.atlas_office_open_job_result(self.route,self.job,C.byref(z))==0 and z.result.code==CODE['STALE_GRANT'] and z.result.outcome==OUT['NONE']
            assert l.atlas_office_open_job_ack(self.route,self.job)==OK and c.j.snapshot()['phase']==0
            assert self.wcpu.op(68)[0]==1 and self.fs.read()==self.old and not self.queries and not c.a.reads and not c.a.writes
            self.ready=False;return
        assert rc==0,(self.errors,bus_reads,bus_writes)
        payload=(((n.boot<<64|n.generation)<<16|n.owner)<<8|n.profile)
        payload=((((payload<<8|n.mode)<<1|n.bank)<<1|n.save)<<32|n.serial)<<32|ticket
        payload=(payload<<64|self.proof.ingress.lease)<<64|self.proof.epoch<<32|version
        assert bus_writes==[(i+2,(payload>>(32*i))&0xffffffff) for i in range(12)]+[(14,ticket),(15,ticket)]
        assert self.wcpu.op(65)[0]==version
        print('PASS actual C writes 12 exact staged identity words, GO and ACK; joint drain',len(bus_reads),'reads',flush=True)
    elif self.offer_cdc:
        self.exported=DispatchContext()
        assert l.atlas_office_open_dispatch_launch_offer_aon1_fixture(self.dispatch,notice.serial,ticket,C.byref(out),C.byref(self.exported))==0
        assert bytes(self.exported)==bytes(self.proof)
    else:assert l.atlas_office_open_dispatch_launch(self.dispatch,notice.serial,ticket,C.byref(out))==0
    self.job=out.value;assert self.job==(notice.serial<<32)|ticket
    if self.continuous:
        self.run_continuous(notice,ticket,ep.value,version)
        self.ready=False
        return
    # Actual AFSB frames and actual typed C OPEN route; cold native receiver
    # event witness is modeled here. No native app data in AOR bench changed.
    flags=2+4*notice.bank
    for off in range(0,self.total+1,60):
        if off>=self.total:break
        self.observation.offset=off;self.observation.count=min(60,self.total-off)
        q=request(self.g,ep.value,self.profile,7,5,6,self.total,off,flags,1,0)
        c.a.reads.clear();c.a.writes.clear();assert c.a.rtl.fill(q)['req'];assert c.pump()==OK
        resp=bytes(c.a.writes);assert bytes(c.a.reads)==q and resp[60:120]==self.state[off:off+60].ljust(60,b'\0')
        assert resp==b''.join(struct.pack('<H',c.a.rtl.op(3)['cdata'])for _ in range(62))
        assert c.a.rtl.op(1,3)['state']==IDLE
        assert zlib.crc32(resp[:120])==struct.unpack_from('<I',resp,120)[0]
    self.observation.scope=2;self.observation.offset=self.total;self.observation.count=0;self.observation.crc_verified=1;self.observation.candidate_crc=self.crc
    q=request(self.g,ep.value,self.profile,7,5,6,self.total,self.total,flags,2,self.crc)
    c.a.reads.clear();c.a.writes.clear();assert c.a.rtl.fill(q)['req'];assert c.pump()==OK
    resp=bytes(c.a.writes);assert resp[22]==3 and resp[60:120]==bytes(60)
    assert resp==b''.join(struct.pack('<H',c.a.rtl.op(3)['cdata'])for _ in range(62))
    assert c.a.rtl.op(1,3)['state']==IDLE
    self.observation.scope=3;self.observation.current_bank=1-notice.bank;self.observation.exclusive=0;self.observation.receiving=0;self.observation.scrubbed=1
    assert l.atlas_office_open_job_run(self.route,self.job)==0
    z=Job();assert l.atlas_office_open_job_result(self.route,self.job,C.byref(z))==0
    assert z.name.decode()==self.filename and z.delivery.current_bank==1-notice.bank and z.result.outcome==OUT['NONE']
    assert l.atlas_office_open_job_ack(self.route,self.job)==OK and c.j.snapshot()['phase']==0
    assert self.fs.read()==self.old and not self.revokes
    self.ready=False
 def run_continuous(self,notice,ticket,ep,version):
    l=self.l;c=self.sc;live=c.a.rtl;flags=2+4*notice.bank
    if not self.offer_window:live.op(15,ep)
    # Source-only CDC uses the exact struct returned in the same C
    # selection call, not a rebuilt offer from arbitrary inputs.
    if self.offer_window:accepted=version
    else:
        n=self.exported.notice if self.offer_cdc else notice
        t=self.exported.ticket if self.offer_cdc else ticket
        v=self.exported.version if self.offer_cdc else version
        packed=n.owner+(n.profile<<16)+(n.mode<<24)+(n.bank<<32)+(n.save<<33)
        if self.offer_cdc:
            assert self.exported.ingress.boot==n.boot and self.exported.ingress.owner==n.owner
            assert self.wcpu.op(64,n.boot,n.generation,self.exported.ingress.lease,self.exported.epoch)[0]==1
        accepted=self.wcpu.op(60,n.serial,t,packed,v)[0]
    if self.wrong_offer:
        assert accepted==0
        assert l.atlas_sup_withdraw(c.s)!=OK
        z=Job();assert l.atlas_office_open_job_result(self.route,self.job,C.byref(z))==0 and z.result.code==CODE['STALE_GRANT'] and z.result.outcome==OUT['NONE']
        assert l.atlas_office_open_job_ack(self.route,self.job)==OK and c.j.snapshot()['phase']==0
        assert self.wcpu.op(63)[0]==1 and self.fs.read()==self.old and not self.queries and not c.a.reads and not c.a.writes
        return
    assert accepted==version
    print('PASS selected read-only grant offered at actual scheduler' if self.aon1 else 'PASS actual post-dialog entry fixture and newly bound read grant',version,flush=True)
    for j in range(6):
        v=live.op(14);assert v['event']==1 and v['scope']==(2 if j==5 else 1),v
        c.a.reads.clear();c.a.writes.clear();assert c.pump()==OK,(j,c.a.calls,len(c.a.reads),len(c.a.writes),self.queries,c.a.errors,self.errors,list(live.history))
        off=60*j if j<5 else self.total;op=1 if j<5 else 2
        assert bytes(c.a.reads)==request(self.g,ep,self.profile,version,version,version,self.total,off,flags,op,self.crc if op==2 else 0)
        q=bytes(c.a.writes);assert q[60:120]==(self.state[off:off+60] if op==1 else b'').ljust(60,b'\0')
        assert zlib.crc32(q[:120])==struct.unpack_from('<I',q,120)[0]
        print('PASS actual native AFSB OPEN frame',j+1,'of 6',flush=True)
    v=live.op(14);assert v['event']==2 and v['scope']==4 and v['state']==IDLE,v
    assert l.atlas_office_open_job_run(self.route,self.job)==CODE['INCOMPLETE'] and self.fs.read()==self.old
    v=live.op(14);assert v['event']==3 and v['scope']==3 and v['delivered_id']==6*ticket,v
    assert l.atlas_office_open_job_run(self.route,self.job)==0,(self.errors,c.a.errors,live.last)
    z=Job();assert l.atlas_office_open_job_result(self.route,self.job,C.byref(z))==0
    assert z.name.decode()==self.filename and z.delivery.current_bank==1-notice.bank and z.result.outcome==OUT['NONE']
    assert l.atlas_office_open_job_ack(self.route,self.job)==OK and c.j.snapshot()['phase']==0
    assert self.fs.read()==self.old and not self.revokes and not self.errors and not c.a.errors
    assert self.queries==list(range(1,15*ticket+1)),self.queries
    assert self.wcpu.op(61)[0]==1
    self.completed+=1
    if self.repeat_open:c.a.enabled=False
    replay=C.c_uint64(0xdead);assert l.atlas_office_open_dispatch_launch(self.dispatch,notice.serial,ticket,C.byref(replay))==CODE['STALE_GRANT'] and not replay.value
    print('PASS same CPU OPEN, actual AOW3, AFSB words',6*(282+62),'coherent queries',len(self.queries),'bank/pixel/cleanup checks',self.wcpu.op(12)[0],flush=True)
 def close(self):
    if self.dispatch:self.l.atlas_office_open_dispatch_destroy(self.dispatch);self.dispatch=None
    if self.route:self.sc.close();self.l.atlas_office_open_route_destroy(self.route);self.route=None
    if self.client:self.l.atlas_office_open_witness_client_destroy(self.client);self.client=None
    super().close()
