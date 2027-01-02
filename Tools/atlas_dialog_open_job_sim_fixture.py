"""Native dialog result to actual guarded OPEN route (synthetic store).
Separate AFSB receiver model; independent exact native receiver is
qualified separately. No physical grant, file write, or actual app
state mutation in the native dialog simulation.
"""
import ctypes as C,struct,subprocess,zlib
from pathlib import Path
from atlas_dialog_guarded_sim_fixture import GuardedChoice,P
from test_atlas_office_route import library
from test_atlas_office_open_route import bind,DispatchContext,DispatchIo,DISPATCH_OBS,REVOKE,HOT_PIN,Job
from test_atlas_file_supervisor import Scenario,OK
from test_atlas_file_transport import RTL,IDLE
from test_atlas_office_open_wire import Observed,Observe,Provider,request
from test_atlas_file_rpc import ROOT,Ingress,Rcp,CODE,OUT

class GuardedOpenJob(GuardedChoice):
 def __init__(self, directory, files, notice_cb, choice_cb, w, profile, image, state, owner, iv):
    directory=Path(directory);build_dir=directory.with_name(directory.name+'-build');build_dir.mkdir()
    l=bind(library(build_dir,('atlas_office_open_wire.c','atlas_office_open_route.c',
        'atlas_native_office_selection.c','atlas_native_office_dialog_choice.c',
        'atlas_office_open_dispatch.c','atlas_file_mount_witness.c')))
    libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';exe=build_dir/'afsb'
    subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s','tb_atlas_file_transport_cosim','-o',str(exe),str(hw/'atlas_file_transport.sv'),str(hw/'tb_atlas_file_transport_cosim.sv')],check=True)
    self.sc=Scenario(l,directory,RTL([str(iv/'bin/vvp'),'-M',str(libs),str(exe)]),files=files)
    assert self.sc.boot==1
    self.route=None;self.dispatch=None;self.wcpu=w;self.revokes=0;self.ready=False;self.observation=None;self.proof=None;self.job=0
    self.state=state;self.crc=zlib.crc32(state);self.total=len(state);self.profile=profile
    super().__init__(directory/'store',files,notice_cb,choice_cb,lib=l,existing=self.sc.store,boot=self.sc.boot)
    self.g=Ingress(self.sc.boot,1,owner);self.pin=(C.c_uint8*32).from_buffer_copy(HOT_PIN)
    @Observe
    def obs(_,out):
        if self.observation is None:return -1
        out[0]=self.observation;return 0
    self.route_cb=obs;self.provider=Provider(None,obs)
    self.route=l.atlas_office_open_route_create(profile,self.pin,image,len(image),self.s,C.byref(self.provider));assert self.route
    assert l.atlas_office_open_route_attach(self.route,self.sc.s)==OK and self.sc.finish()==OK
    for name,args,ret in (
        ('atlas_office_open_dispatch_create',[P,P,C.POINTER(DispatchIo)],P),
        ('atlas_office_open_dispatch_resolve',[P,C.c_uint32,C.c_uint32],C.c_uint16),
        ('atlas_office_open_dispatch_launch',[P,C.c_uint32,C.c_uint32,C.POINTER(C.c_uint64)],C.c_uint16),
        ('atlas_office_open_dispatch_destroy',[P],None),
        ('atlas_sup_withdraw',[P],C.c_int)):
        fn=getattr(l,name);fn.argtypes=args;fn.restype=ret
    @DISPATCH_OBS
    def observe(_,pin,out):
        if bytes(pin[:32])!=HOT_PIN:return -1
        if not self.ready:return 0
        n=self.proof.notice;packed=n.owner+(n.profile<<16)+(n.mode<<24)+(n.bank<<32)+(n.save<<33)
        if self.wcpu.op(32,n.serial,self.proof.ticket,packed)[0]!=1:return -1
        if self.sc.a.transport.live(self.sc.a.transport.context,C.byref(self.g),C.byref(self.receipt))!=1:return -1
        out[0]=self.proof;return 1
    @REVOKE
    def revoke(_):self.revokes+=1;l.atlas_sup_withdraw(self.sc.s)
    self.dispatch_io=DispatchIo(None,observe,revoke)
    self.dispatch=l.atlas_office_open_dispatch_create(self.c,self.route,C.byref(self.dispatch_io));assert self.dispatch
 def resolve(self,notice,ticket,expected,name=None):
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
    c.g=self.g;c.a.allow(self.g,c.old.receipt)
    ep=C.c_uint32();why=C.c_uint16();assert l.atlas_sup_bind(c.s,C.byref(self.g),C.byref(self.receipt),0,C.byref(ep),C.byref(why))==OK
    self.proof=DispatchContext(notice,ticket,self.g,self.receipt,ep.value,7,5,6,1,1,1,0,1)
    self.ready=True
    self.observation=Observed(self.g,self.receipt,self.pin,ep.value,7,0,0,5,6,self.total,60,self.profile,1,2,notice.bank,notice.bank,1,1,0,0)
    out=C.c_uint64();assert l.atlas_office_open_dispatch_launch(self.dispatch,notice.serial,ticket,C.byref(out))==0
    self.job=out.value;assert self.job==(notice.serial<<32)|ticket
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
    assert z.name.decode()=='B'+('.ASH' if self.profile==1 else '.ADB') and z.delivery.current_bank==1-notice.bank and z.result.outcome==OUT['NONE']
    assert l.atlas_office_open_job_ack(self.route,self.job)==OK and c.j.snapshot()['phase']==0
    assert self.fs.read()==self.old and not self.revokes
    self.ready=False
 def close(self):
    if self.dispatch:self.l.atlas_office_open_dispatch_destroy(self.dispatch);self.dispatch=None
    if self.route:self.sc.close();self.l.atlas_office_open_route_destroy(self.route);self.route=None
    super().close()
