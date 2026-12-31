"""C AFSM client against actual RTL relative port; real managed C owner plan.
The two CPU/AFSM simulations are separate; no physical access.
"""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile,os
from pathlib import Path
from test_atlas_file_hps_service import load_service,ServiceNativePeer
from test_atlas_file_hps_link import READ32,WRITE32,Ingress,Rcp,pyr,OK,DENIED,FAULT
from test_atlas_atx3_file_begin_transport import compile_core,app_prepare
from test_atlas_atx3_file_status import builds
from test_atlas_atx3_file_stream import streamapp
from test_atlas_dos_write_gate import Linked
ROOT=Path(__file__).resolve().parents[1]
FENCE=C.CFUNCTYPE(None,C.c_void_p)
class IO(C.Structure):
    _fields_=[("context",C.c_void_p),("read32",READ32),("write32",WRITE32),("emergency",FENCE)]
class Bus:
    def __init__(self,cmd):
        self.p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        assert self.p.stdout.readline().strip()=="READY"
        self.writes=[];self.errors=[];self.fences=0;self.lose_write=False;self.corrupt=None
        self.rd=READ32(self.read);self.wr=WRITE32(self.write);self.fence=FENCE(self.emergency)
        self.io=IO(None,self.rd,self.wr,self.fence)
    def op(self,k,a=0,d=0):
        self.p.stdin.write(f"{k} {a} {d:x}\n");self.p.stdin.flush()
        s=self.p.stdout.readline().split();assert len(s)==2 and s[0]=="R",s
        return int(s[1],16)
    def read(self,_,reg,p):
        try:
            v=self.op(1,reg)
            if self.corrupt==reg:v^=1
            p[0]=v;return 0
        except Exception as e:self.errors.append(e);return -1
    def write(self,_,reg,v):
        try:
            self.writes.append((reg,v));self.op(2,reg,v)
            if self.lose_write and reg==9:return -1
            return 0
        except Exception as e:self.errors.append(e);return -1
    def emergency(self,_):self.fences+=1
    def close(self):
        self.p.stdin.close();self.p.wait(timeout=10);self.p.stdout.close();assert not self.errors,self.errors
def load(path):
    l=load_service(path,[Path(os.environ.get("ATLAS_ADMIN_CLIENT_SOURCE",ROOT/"Software/tools/atlas_file_admin_client.c"))])
    v=C.c_void_p
    l.atlas_file_admin_open.argtypes=[C.POINTER(IO),C.c_uint,C.POINTER(v)]
    l.atlas_file_admin_open.restype=C.c_int
    for name in ("claim_loader","heartbeat","start_manager","stop_owner","stop_manager","stop_all"):
        f=getattr(l,"atlas_file_admin_"+name);f.argtypes=[v];f.restype=C.c_int
    l.atlas_file_admin_publish_owner.argtypes=[v,v];l.atlas_file_admin_publish_owner.restype=C.c_int
    l.atlas_file_admin_observe_owner.argtypes=[v,C.POINTER(Ingress)];l.atlas_file_admin_observe_owner.restype=C.c_int
    l.atlas_file_admin_destroy.argtypes=[v];l.atlas_file_admin_destroy.restype=None
    return l
def compile_afsm(iv,path):
    hw=ROOT/"Hardware";libs=iv/"lib/x86_64-linux-gnu/ivl"
    subprocess.run([str(iv/"bin/iverilog"),"-B",str(libs),"-g2012","-DAFSM_STREAM","-s","tb_atlas_file_supervisor_mmio","-o",str(path),
        *map(str,[hw/"atlas_file_supervisor_mmio.sv",hw/"atlas_file_admin_window.sv",hw/"atlas_file_board_authority.sv",hw/"tb_atlas_file_supervisor_mmio.sv"])],check=True)
    return [str(iv/"bin/vvp"),"-M",str(libs),str(path)]
class AFSMServiceNativePeer(ServiceNativePeer):
    """Actual managed C service, actual separate AFSM RTL. The fixture
    mirrors *verified* AFSM identity into the pinned CPU bench, never
    granting directly from the caller proposal. Not a physical fabric."""
    def __init__(self,l,root,link,live,cmd):
        self.admin_bus=Bus(cmd);self.admin=C.c_void_p()
        assert l.atlas_file_admin_open(C.byref(self.admin_bus.io),64,C.byref(self.admin))==OK
        assert l.atlas_file_admin_claim_loader(self.admin)==OK
        self.admin_bus.op(3)
        assert l.atlas_file_admin_start_manager(self.admin)==OK
        self.admin_active=False;self.admin_observations=0
        super().__init__(l,root,link,live,managed=True)
    def live(self,ctx,g,r):
        if super().live(ctx,g,r)!=1:return 0
        self.admin_observations+=1
        if self.admin_observations%8==0 and self.l.atlas_file_admin_heartbeat(self.admin)!=OK:return 0
        return int(self.l.atlas_file_admin_observe_owner(self.admin,g)==OK)
    def bind(self,lease=1,expected=OK,**kw):
        assert expected==OK and not kw
        plan=C.c_void_p();g=Ingress();r=Rcp()
        assert self.l.atlas_file_hps_owner_prepare(self.service,7,C.byref(plan))==OK
        assert self.l.atlas_file_hps_owner_view(plan,C.byref(g),C.byref(r))==OK
        assert (g.boot,g.lease,g.owner)==(self.boot,lease,7)
        assert self.l.atlas_file_admin_publish_owner(self.admin,plan)==OK
        assert self.l.atlas_file_admin_observe_owner(self.admin,C.byref(g))==OK
        observed=(self.admin_bus.op(1,12)|(self.admin_bus.op(1,13)<<32),
                  self.admin_bus.op(1,14)|(self.admin_bus.op(1,15)<<32),self.admin_bus.op(1,16))
        assert observed==(g.boot,g.lease,g.owner)
        self.identity=observed;self.witness=pyr(r);self.admin_active=True
        self.bus.op(5,*observed[:2],observed[2]|0x10000)
        e=C.c_uint32();why=C.c_uint16()
        rc=self.l.atlas_file_hps_owner_activate(C.byref(plan),self.t,C.byref(e),C.byref(why))
        assert rc==OK and not plan and e.value,(rc,why.value)
        self.epoch=e.value;return rc
    def finish(self):
        rc=super().finish()
        if rc==OK and self.admin_active:
            assert self.l.atlas_file_admin_stop_owner(self.admin)==OK
            self.admin_active=False
        return rc
    def close(self):
        super().close()
        try:
            if not self.admin_active:
                assert self.l.atlas_file_admin_stop_manager(self.admin)==OK
                assert self.l.atlas_file_admin_stop_all(self.admin)==OK
            assert not self.admin_bus.fences
            print("PASS AFSM live identity observations",self.admin_observations,flush=True)
        finally:
            self.l.atlas_file_admin_destroy(self.admin);self.admin_bus.close()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--iverilog-root",required=True,type=Path);p.add_argument("--font",required=True,type=Path);p.add_argument("--fast",action="store_true");a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);l=load(d/"admin.so");cmd=compile_afsm(a.iverilog_root.resolve(),d/"afsm")
        def session(b):
            h=C.c_void_p();assert l.atlas_file_admin_open(C.byref(b.io),64,C.byref(h))==OK and h
            assert l.atlas_file_admin_claim_loader(h)==OK
            return h
        def start(b,h):
            b.op(3);assert l.atlas_file_admin_start_manager(h)==OK
        b=Bus(cmd);h=session(b)
        try:
            n=len(b.writes);assert l.atlas_file_admin_start_manager(h)==DENIED and len(b.writes)==n
            b.op(3);b.op(4,d=1);assert l.atlas_file_admin_start_manager(h)==DENIED and len(b.writes)==n
            b.op(4,d=2);assert l.atlas_file_admin_start_manager(h)==DENIED and len(b.writes)==n
            b.op(4,d=3);assert l.atlas_file_admin_start_manager(h)==OK
            n=len(b.writes);assert l.atlas_file_admin_publish_owner(h,None)==DENIED and len(b.writes)==n
            n=len(b.writes);assert l.atlas_file_admin_stop_manager(h)==OK
            assert len(b.writes)==n+1
            assert l.atlas_file_admin_stop_all(h)==OK
            n=len(b.writes);assert l.atlas_file_admin_heartbeat(h)!=OK and len(b.writes)==n
        finally:l.atlas_file_admin_destroy(h);b.close()
        print("PASS typed loader, manager, both drains, invalid opaque plan, normal STOP")
        for fault in ("ambiguous-write","sequence","expiry","unknown-id"):
            b=Bus(cmd);h=C.c_void_p()
            try:
                if fault=="unknown-id":
                    b.corrupt=0;assert l.atlas_file_admin_open(C.byref(b.io),64,C.byref(h))!=OK and not h and not b.writes
                    continue
                h=session(b);start(b,h)
                if fault=="ambiguous-write":b.lose_write=True
                elif fault=="sequence":b.corrupt=3
                else:b.op(5)
                before=len(b.writes);assert l.atlas_file_admin_heartbeat(h)==FAULT and b.fences==1
                assert len(b.writes)==before+(fault=="ambiguous-write")
                n=len(b.writes)
                assert l.atlas_file_admin_heartbeat(h)==FAULT and l.atlas_file_admin_stop_all(h)==FAULT
                assert len(b.writes)==n and b.fences==1
                if fault=="ambiguous-write":assert b.op(1,11)==3 # actual command executed once, acknowledgement lost
            finally:
                if h:l.atlas_file_admin_destroy(h)
                b.close()
            print("PASS no replay/fenced",fault)
        if a.fast:return
        raw,labels,_=builds(a.font);assert hashlib.sha256(raw).hexdigest()=="9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b"
        rom=d/"rom";rom.write_text("".join(f"{w:04x}\n" for w in struct.unpack("<90112H",raw)))
        # The same independently observed pinned CPU/service entry as
        # the previous managed owner tests, without a fake plan object.
        args=dict(entry="DOS1D_APP_BOUNDARY",return_="KEY_POLL",read="APP_READ",commit="APP_COMMIT",timer="TIMER_ISR",kernel="KERNEL_START",kernel_return="CONSOLE_STEP",call="SHELL_APP_RENDER_OK",done="DOS2K_DONE",trap="DOS2K_TRAP",page="DOS2K_PAGE",ret="DOS2K_RETURN_WRITE",crc="DOS2K_REQUEST_CRC",txpc="DOS2K_TRANSPORT",replycrc="DOS2K_CRC_INIT",semantic="DOS2K_RESPONSE_SEMANTIC",
          soft_req="DOS2L_REQUEST_SOFT",soft_reply="DOS2L_REPLY_SOFT",hw_start="DOS2L_CRC_DRIVER",hw_end="DOS2L_CRC_END",irqpc="DOS2L_CRC_PUSHED",pending="DOS2O_PENDING",resume="DOS2O_RESUME",pendwrite="DOS2O_PENDING_WRITE",
          app_first="SHELL_APP_BEGIN",app_loaded="SHELL_APP_LOADED",app_started="SHELL_APP_STARTED",app_render="SHELL_APP_RENDER",app_key="SHELL_APP_KEY",app_key_done="SHELL_APP_KEY_DONE",app_reply="DOS2X_REPLY_BODY",app_restore="SHELL_APP_RESTORE",app_toggle="SHELL_APP_TOGGLE",native_call="DOS2K_CALL",echo_start="DOS2W_ECHO_BEGIN",echo_end="DOS2W_ECHO_END",app_trap="DOS2W_TRAP",typed_trap="DOS2U_TRAP",loader_trap="DOS2R_LOADER_TRAP",owner_trap="DOS_OWNER_STOP",app_error="SHELL_APP_ERROR",x_restore="DOS2X_RESTORE_WRITE",y_echo_start="DOS2Y_ECHO_BEGIN",y_echo_end="DOS2Y_ECHO_END")
        native=compile_core(a.iverilog_root.resolve(),d/"rtl",True,False,True,grant=True,witness_labels=labels)+[f"+rom={rom}"]+[f"+{k.rstrip('_')}={labels[v][1]}" for k,v in args.items()]
        b=Bus(cmd);h=session(b);start(b,h)
        c=ServiceNativePeer(l,d/"managed",Linked(native),True,managed=True)
        try:
            app_prepare(c,streamapp(b"NEW.BIN",b"xy",(b"x",b"y")))
            assert c.finish()==OK
            plan=C.c_void_p();g=Ingress();r=Rcp()
            assert l.atlas_file_hps_owner_prepare(c.service,7,C.byref(plan))==OK
            assert l.atlas_file_hps_owner_view(plan,C.byref(g),C.byref(r))==OK
            assert l.atlas_file_admin_publish_owner(h,plan)==OK
            assert l.atlas_file_admin_observe_owner(h,C.byref(g))==OK
            wrong=Ingress(g.boot,g.lease+1,g.owner);assert l.atlas_file_admin_observe_owner(h,C.byref(wrong))==DENIED
            assert (b.op(1,12),b.op(1,14),b.op(1,16))==(g.boot,g.lease,g.owner)
            # Publishing is deliberately not activation. Native service
            # plan is still live; cancel after explicit board withdrawal.
            assert l.atlas_file_admin_stop_owner(h)==OK
            assert l.atlas_file_hps_owner_cancel(C.byref(plan))==OK and not plan
            assert c.close_service()==OK
        finally:
            c.close();l.atlas_file_admin_destroy(h);b.close()
        print("PASS actual durable managed C plan → typed AFSM RTL owner → actual state readback → explicit withdrawal")
if __name__=="__main__":main()
