"""Trusted Linux file-service composition on actual pinned native ROM RTL.
Only disposable regular images; board identity is a test-only witness.
"""
import argparse,ctypes as C,struct,hashlib,json,tempfile,os,fnmatch
from pathlib import Path
from test_atlas_file_hps_grant_native import GrantNativePeer
from test_atlas_file_hps_bulk_native import NativeBus
from test_atlas_file_hps_bulk_link import load_bulk
from test_atlas_file_hps_link import IO,READ32,WRITE32,LIVE,Ingress,rcp,pyr,OK,WAIT,DENIED,FAULT,NEEDS,RESTART
from test_atlas_file_journal import State,decode as decode_journal,NEW,OPEN,CLEAR,PENDING,RESOLVED,PROPOSED
from test_atlas_file_rpc import ROOT,Rcp,GenerationStore,build_image,decode,BEGIN,CHUNK,COMMIT,RELEASE,md
from test_atlas_atx3_file_begin_transport import compile_core,app_prepare
from test_atlas_atx3_file_status import builds
from test_atlas_atx3_file_stream import streamapp
from test_atlas_dos_write_gate import Linked
from atlasfs import update_copy

class Config(C.Structure):
    _fields_=[("journal_path",C.c_char_p),("volume_path",C.c_char_p),("create_journal",C.c_int),
             ("retries",C.c_uint),("poll_limit",C.c_uint),("idle_ms",C.c_uint32),
             ("afsb",IO),("afge",IO)]

def load_service(path,extra_sources=()):
    p=ROOT/"Software/tools"
    l=load_bulk(path,[Path(os.environ.get("ATLAS_HPS_GRANT_SOURCE",p/"atlas_file_hps_grant.c")),p/"atlas_file_mount_witness.c",Path(os.environ.get("ATLAS_HPS_SERVICE_SOURCE",p/"atlas_file_hps_service.c")),p/"atlas_document_capture.c",p/"atlas_native_doc_wire.c",p/"atlas_native_doc_witness_client.c",Path(os.environ.get("ATLAS_HPS_DOC_ROUTE_SOURCE",p/"atlas_native_doc_route.c")),*extra_sources])
    v=C.c_void_p
    l.atlas_file_hps_service_open.argtypes=[C.POINTER(Config),C.POINTER(v)]
    l.atlas_file_hps_service_open_managed.argtypes=[C.POINTER(Config),C.POINTER(v)]
    l.atlas_file_hps_service_open_managed.restype=C.c_int
    l.atlas_file_hps_owner_prepare.argtypes=[v,C.c_uint16,C.POINTER(v)];l.atlas_file_hps_owner_prepare.restype=C.c_int
    l.atlas_file_hps_owner_view.argtypes=[v,C.POINTER(Ingress),C.POINTER(Rcp)];l.atlas_file_hps_owner_view.restype=C.c_int
    l.atlas_file_hps_owner_activate.argtypes=[C.POINTER(v),C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint16)];l.atlas_file_hps_owner_activate.restype=C.c_int
    l.atlas_file_hps_owner_cancel.argtypes=[C.POINTER(v)];l.atlas_file_hps_owner_cancel.restype=C.c_int
    l.atlas_file_hps_service_state.argtypes=[v,C.POINTER(State)]
    l.atlas_file_hps_service_bind.argtypes=[v,C.POINTER(Ingress),C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint16)]
    l.atlas_file_hps_service_pump.argtypes=[v,C.c_uint64]
    l.atlas_file_hps_service_finish.argtypes=[v]
    l.atlas_file_hps_service_release_gate.argtypes=[v];l.atlas_file_hps_service_release_gate.restype=C.c_int
    l.atlas_file_hps_release_begin.argtypes=[v,C.POINTER(v)];l.atlas_file_hps_release_begin.restype=C.c_int
    l.atlas_file_hps_release_check.argtypes=[v];l.atlas_file_hps_release_check.restype=C.c_int
    l.atlas_file_hps_release_end.argtypes=[C.POINTER(v),C.c_int];l.atlas_file_hps_release_end.restype=C.c_int
    l.atlas_file_hps_service_recover.argtypes=[v,C.POINTER(C.c_uint8),C.POINTER(Rcp)]
    l.atlas_file_hps_service_close.argtypes=[C.POINTER(v),C.c_int]
    l.atlas_file_hps_service_abandon.argtypes=[v];l.atlas_file_hps_service_abandon.restype=None
    for name in ("open","state","bind","pump","finish","recover","close"):getattr(l,"atlas_file_hps_service_"+name).restype=C.c_int
    return l

class JournalReadback:
    def __init__(self,l,owner,root):self.l=l;self.owner=owner;self.root=root
    def snapshot(self):
        s=State();assert self.l.atlas_file_hps_service_state(self.owner.service,C.byref(s))==0
        d=decode_journal((self.root/"EPOCH.AEJ").read_bytes())
        assert (s.boot,s.serial,s.phase,s.outcome)==(d["boot"],d["serial"],d["phase"],d["outcome"])
        return d

class ServiceNativePeer(GrantNativePeer):
    def __init__(self,l,root,link,live,create=NEW,managed=False):
        # Reuse only the register-level simulation callbacks, not the
        # old Python composition of journal/store/supervisor/grant.
        self.l=l;self.root=root;self.bus=NativeBus(link);self.link_native=link
        self.errors=[];self.fault=None;self.last_action=0;self.identity=None;self.witness=None;self.enabled=True
        self.live_wait=live;self.capture_words=[];self.reply_words=[]
        self.grant_reads=0;self.grant_writes=[];self.grant_fault=None;self.grant_alter=None
        self.rd=READ32(self.read);self.wr=WRITE32(self.write);self.lv=LIVE(self.live);self.io=IO(None,self.rd,self.wr,self.lv)
        self.g_rd=READ32(self.read_grant);self.g_wr=WRITE32(self.write_grant);self.g_lv=LIVE(self.live);self.gio=IO(None,self.g_rd,self.g_wr,self.g_lv)
        self.t=0;self.frames=0;self.hash=hashlib.sha256();self.rows=[]
        if create:
            root.mkdir();(root/"journal").mkdir(mode=0o700)
            GenerationStore.initialize(root/"store",build_image({"OLD.TXT":b"a"}))
        self.store=GenerationStore(root/"store");self.old=self.store.read()
        self.c=Config(os.fsencode(root/"journal"),os.fsencode(root/"store"),create,3,10000,10000,self.io,self.gio)
        self.service=C.c_void_p();open_service=l.atlas_file_hps_service_open_managed if managed else l.atlas_file_hps_service_open;assert open_service(C.byref(self.c),C.byref(self.service))==OK
        self.j=JournalReadback(l,self,root/"journal");self.boot=self.j.snapshot()["boot"];self.epoch=0
    def bind(self,lease=1,expected=OK,*,wrong_boot=False,wrong_witness=False):
        self.identity=(self.boot,lease,7)
        self.witness=self.old.receipt if wrong_witness else self.store.read().receipt
        self.bus.op(5,self.boot,lease,7|0x10000)
        e=C.c_uint32(999);why=C.c_uint16();g=Ingress(self.boot+int(wrong_boot),lease,7)
        r=self.l.atlas_file_hps_service_bind(self.service,C.byref(g),self.t,C.byref(e),C.byref(why))
        assert r==expected,(r,why.value,expected)
        self.epoch=e.value
        assert bool(self.epoch)==(r==OK)
        return r
    def pump(self):
        self.t+=1;return self.l.atlas_file_hps_service_pump(self.service,self.t)
    def finish(self):return self.l.atlas_file_hps_service_finish(self.service)
    def recover(self):
        k=C.c_uint8();r=Rcp();x=self.l.atlas_file_hps_service_recover(self.service,C.byref(k),C.byref(r))
        return x,k.value,pyr(r) if r.sectors else None
    def close_service(self,retain=0):
        r=self.l.atlas_file_hps_service_close(C.byref(self.service),retain)
        return r
    def close(self):
        if self.service:self.l.atlas_file_hps_service_abandon(self.service);self.service=C.c_void_p()
        assert not self.errors,self.errors
        self.bus.close()

class ManagedServiceNativePeer(ServiceNativePeer):
    """Actual managed C service, independent simulated board owner peer.
    Used by complete native guest stream tests, not a production provider."""
    def __init__(self,l,root,link,live,create=NEW):
        super().__init__(l,root,link,live,create,managed=True)
    def bind(self,lease=1,expected=OK,*,wrong_boot=False,wrong_witness=False):
        assert expected==OK and not wrong_boot and not wrong_witness
        plan=C.c_void_p();g=Ingress();r=Rcp()
        assert self.l.atlas_file_hps_owner_prepare(self.service,7,C.byref(plan))==OK and plan
        assert self.l.atlas_file_hps_owner_view(plan,C.byref(g),C.byref(r))==OK
        assert (g.boot,g.lease,g.owner)==(self.boot,lease,7)
        self.identity=(g.boot,g.lease,g.owner);self.witness=pyr(r)
        self.bus.op(5,g.boot,g.lease,g.owner|0x10000)
        e=C.c_uint32(999);why=C.c_uint16()
        rc=self.l.atlas_file_hps_owner_activate(C.byref(plan),self.t,C.byref(e),C.byref(why))
        assert rc==OK and not plan and e.value,(rc,why.value)
        self.epoch=e.value
        return rc

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--font",required=True,type=Path);p.add_argument("--iverilog-root",required=True,type=Path)
    p.add_argument("--case");p.add_argument("--report",type=Path);a=p.parse_args()
    raw,l,b=builds(a.font)
    assert hashlib.sha256(raw).hexdigest()=="9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b"
    report={}
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);rom=d/"rom";rom.write_text("".join(f"{w:04x}\n" for w in struct.unpack("<90112H",raw)))
        lib=load_service(d/"service.so")
        args=dict(entry="DOS1D_APP_BOUNDARY",return_="KEY_POLL",read="APP_READ",commit="APP_COMMIT",timer="TIMER_ISR",kernel="KERNEL_START",kernel_return="CONSOLE_STEP",call="SHELL_APP_RENDER_OK",done="DOS2K_DONE",trap="DOS2K_TRAP",page="DOS2K_PAGE",ret="DOS2K_RETURN_WRITE",crc="DOS2K_REQUEST_CRC",txpc="DOS2K_TRANSPORT",replycrc="DOS2K_CRC_INIT",semantic="DOS2K_RESPONSE_SEMANTIC",
          soft_req="DOS2L_REQUEST_SOFT",soft_reply="DOS2L_REPLY_SOFT",hw_start="DOS2L_CRC_DRIVER",hw_end="DOS2L_CRC_END",irqpc="DOS2L_CRC_PUSHED",pending="DOS2O_PENDING",resume="DOS2O_RESUME",pendwrite="DOS2O_PENDING_WRITE",
          app_first="SHELL_APP_BEGIN",app_loaded="SHELL_APP_LOADED",app_started="SHELL_APP_STARTED",app_render="SHELL_APP_RENDER",app_key="SHELL_APP_KEY",app_key_done="SHELL_APP_KEY_DONE",app_reply="DOS2X_REPLY_BODY",app_restore="SHELL_APP_RESTORE",app_toggle="SHELL_APP_TOGGLE",native_call="DOS2K_CALL",echo_start="DOS2W_ECHO_BEGIN",echo_end="DOS2W_ECHO_END",app_trap="DOS2W_TRAP",typed_trap="DOS2U_TRAP",loader_trap="DOS2R_LOADER_TRAP",owner_trap="DOS_OWNER_STOP",app_error="SHELL_APP_ERROR",x_restore="DOS2X_RESTORE_WRITE",y_echo_start="DOS2Y_ECHO_BEGIN",y_echo_end="DOS2Y_ECHO_END")
        cmd=compile_core(a.iverilog_root.resolve(),d/"rtl",True,False,True,grant=True,witness_labels=l)+[f"+rom={rom}"]+[f"+{k.rstrip('_')}={l[v][1]}" for k,v in args.items()]
        for case in ("startup","changed-generation","mount-loss","journal-loss","lost-go","lost-ack","release-gate","release-lease","release-lease-loss","release-lease-end-loss","release-lease-begin-loss","managed-normal","managed-wrong-owner","managed-stale-receipt","managed-new-boot","managed-root-loss","managed-cancel-loss"):
            if a.case and not fnmatch.fnmatchcase(case,a.case):continue
            link=Linked(cmd);c=ServiceNativePeer(lib,d/case,link,True,managed=case.startswith("managed-"))
            try:
                assert not link.op(52)["data"]
                if case=="release-gate":assert lib.atlas_file_hps_service_release_gate(c.service)==0
                if case.startswith("release-lease") or case.startswith("managed-"):
                    denied=C.c_void_p()
                    assert lib.atlas_file_hps_release_begin(c.service,C.byref(denied))==DENIED and not denied
                    if case.startswith("managed-"):assert lib.atlas_file_hps_owner_prepare(c.service,7,C.byref(denied))==DENIED and not denied
                c.bind(expected=DENIED) # startup drain not yet proven
                assert not c.grant_writes
                app_prepare(c,streamapp(b"NEW.BIN",b"xy",(b"x",b"y")))
                c.bind(expected=DENIED,wrong_boot=True)
                if case=="release-gate":
                    denied=C.c_void_p();assert lib.atlas_file_hps_owner_prepare(c.service,7,C.byref(denied))==DENIED and not denied
                    def ready():return lib.atlas_file_hps_service_release_gate(c.service)
                    assert ready()==1
                    c.bind();assert not ready()
                    assert c.finish()==OK and c.j.snapshot()["phase"]==CLEAR
                    n=len(c.grant_writes);w=c.bus.counts[0];assert ready()==1
                    c.fault=lambda peer,kind,reg,val:(val&~0x40,) if kind=="R" and reg==1 else None
                    assert not ready();c.fault=None
                    c.grant_fault=lambda kind,reg,val:(val&~0x40,) if kind=="R" and reg==1 else None
                    assert not ready()
                    c.grant_fault=lambda kind,reg,val:(val|0x200,) if kind=="R" and reg==1 else None
                    assert not ready()
                    c.grant_fault=lambda kind,reg,val:-1 if kind=="R" and reg==0 else None
                    assert not ready()
                    c.grant_fault=None
                    snapshots=[]
                    def unstable(kind,reg,val):
                        if kind=="R" and reg==1:
                            snapshots.append(val)
                            return (val^1,) if len(snapshots)==2 else None
                    c.grant_fault=unstable;assert not ready() and len(snapshots)==2
                    c.grant_fault=None
                    assert ready()==1 and len(c.grant_writes)==n and c.bus.counts[0]==w
                    jr=c.root/"journal";detached=c.root/"detached";jr.rename(detached);jr.mkdir(mode=0o700)
                    assert not ready()
                    jr.rmdir();detached.rename(jr);assert not ready() # sticky mount witness
                    assert c.store.read()==c.old
                    report[case]={"fresh_two_port_status":True,"active_denied":True,"changed_drain_denied":True,"afsb_drain_denied":True,"unstable_snapshot_denied":True,
                                  "live_grant_denied":True,"lost_read_denied":True,"sticky_root_loss":True,"no_grant_writes":True}
                    print("PASS service",case,report[case],flush=True);continue
                elif case.startswith("release-lease"):
                    lease=C.c_void_p();extra=C.c_void_p()
                    def acquire():return lib.atlas_file_hps_release_begin(c.service,C.byref(lease))
                    def check():return lib.atlas_file_hps_release_check(lease)
                    def end(ok):return lib.atlas_file_hps_release_end(C.byref(lease),ok)
                    c.bind();assert acquire()==DENIED and not lease
                    assert c.finish()==OK
                    # Independently valid next owner has already appeared
                    # at the native fixture. Only the service release lease
                    # (not a mismatched raw witness) may deny this bind.
                    c.identity=(c.boot,2,7);c.witness=c.store.read().receipt
                    c.bus.op(5,c.boot,2,7|0x10000)
                    n=len(c.grant_writes);w=c.bus.counts[0]
                    if case=="release-lease-begin-loss":
                        reads=[]
                        def lost_open(kind,reg,val):
                            if kind=="R" and reg==1:
                                reads.append(val)
                                if len(reads)>=3:return (val&~0x40,)
                        c.grant_fault=lost_open
                        assert acquire()==NEEDS and not lease and len(reads)==3
                        c.grant_fault=None
                        g=Ingress(c.boot,2,7);epoch=C.c_uint32(999);why=C.c_uint16()
                        assert lib.atlas_file_hps_service_bind(c.service,C.byref(g),c.t,C.byref(epoch),C.byref(why))==DENIED
                        assert len(c.grant_writes)==n and c.bus.counts[0]==w
                        assert c.close_service()==OK
                        report[case]={"second_gate_loss_denied":True,"fresh_bind_denied":True}
                        print("PASS service",case,report[case],flush=True);continue
                    assert acquire()==OK and lease and check()==1
                    assert lib.atlas_file_hps_release_begin(c.service,C.byref(extra))==DENIED and not extra
                    g=Ingress(c.boot,2,7);epoch=C.c_uint32(999);why=C.c_uint16()
                    def direct_bind():
                        return lib.atlas_file_hps_service_bind(c.service,C.byref(g),c.t,C.byref(epoch),C.byref(why))
                    assert direct_bind()==DENIED and epoch.value==0
                    assert c.finish()==DENIED and c.close_service()==DENIED and c.service
                    assert check()==1 and len(c.grant_writes)==n and c.bus.counts[0]==w
                    if case=="release-lease":
                        assert end(1)==OK and not lease
                        c.bind(lease=2);assert c.finish()==OK and c.close_service()==OK
                        report[case]={"exclusive":True,"no_grant_writes_during_release":True,"fresh_bind_after_success":True}
                    else:
                        c.grant_fault=lambda kind,reg,val:(val&~0x40,) if kind=="R" and reg==1 else None
                        if case=="release-lease-loss":
                            assert check()==0;c.grant_fault=None
                            assert check()==0 # observed loss is sticky even after physical readback recovers
                        assert end(1)==NEEDS and not lease
                        c.grant_fault=None
                        assert direct_bind()==DENIED and epoch.value==0
                        assert lib.atlas_file_hps_release_begin(c.service,C.byref(extra))==DENIED and not extra
                        assert len(c.grant_writes)==n and c.bus.counts[0]==w
                        assert c.close_service()==OK and not c.service
                        report[case]={"sticky_loss":True,"post_loss_bind_denied":True,"fresh_release_denied":True,"close_drains":True}
                    assert c.store.read()==c.old
                    print("PASS service",case,report[case],flush=True);continue
                elif case.startswith("managed-"):
                    plan=C.c_void_p();extra=C.c_void_p()
                    def issue(expected_lease,expected_boot=None):
                        assert lib.atlas_file_hps_owner_prepare(c.service,7,C.byref(plan))==OK and plan
                        g=Ingress();r=Rcp()
                        assert lib.atlas_file_hps_owner_view(plan,C.byref(g),C.byref(r))==OK
                        assert (g.boot,g.lease,g.owner)==(c.boot if expected_boot is None else expected_boot,expected_lease,7)
                        assert pyr(r)==c.store.read().receipt
                        return g,r
                    def configure(g,r,wrong=False):
                        c.identity=(g.boot,g.lease+int(wrong),g.owner);c.witness=pyr(r)
                        c.bus.op(5,*c.identity[:2],c.identity[2]|0x10000)
                    def activate(expected,expected_why=None):
                        e=C.c_uint32(999);why=C.c_uint16()
                        rc=lib.atlas_file_hps_owner_activate(C.byref(plan),c.t,C.byref(e),C.byref(why))
                        assert rc==expected,(case,rc,why.value,expected)
                        assert not plan and bool(e.value)==(rc==OK)
                        if expected_why is not None:assert why.value==expected_why,(case,why.value,expected_why)
                        c.epoch=e.value
                    assert c.finish()==OK
                    # A correct raw board-identity witness without a pending
                    # plan must still not enable the legacy bind in managed
                    # mode; this test is not masked by the exclusive plan.
                    raw_g=Ingress(c.boot,1,7);c.identity=(c.boot,1,7);c.witness=c.store.read().receipt
                    c.bus.op(5,c.boot,1,7|0x10000)
                    raw_e=C.c_uint32(999);raw_why=C.c_uint16();raw_w=len(c.grant_writes);raw_ops=c.bus.counts[0]
                    assert lib.atlas_file_hps_service_bind(c.service,C.byref(raw_g),c.t,C.byref(raw_e),C.byref(raw_why))==DENIED
                    assert raw_e.value==0 and raw_why.value==6 and len(c.grant_writes)==raw_w and c.bus.counts[0]==raw_ops
                    assert lib.atlas_file_hps_owner_prepare(c.service,0,C.byref(extra))!=OK and not extra
                    g,r=issue(1);configure(g,r)
                    n=len(c.grant_writes);w=c.bus.counts[0]
                    e=C.c_uint32(999);why=C.c_uint16()
                    assert lib.atlas_file_hps_service_bind(c.service,C.byref(g),c.t,C.byref(e),C.byref(why))==DENIED and not e.value
                    assert lib.atlas_file_hps_owner_prepare(c.service,7,C.byref(extra))==DENIED and not extra
                    assert lib.atlas_file_hps_release_begin(c.service,C.byref(extra))==DENIED and not extra
                    assert c.finish()==DENIED and c.close_service()==DENIED
                    assert len(c.grant_writes)==n and c.bus.counts[0]==w
                    if case=="managed-normal":
                        activate(OK);assert c.finish()==OK
                        g,r=issue(2);assert lib.atlas_file_hps_owner_cancel(C.byref(plan))==OK and not plan
                        g,r=issue(3);configure(g,r);activate(OK)
                        assert c.finish()==OK and c.close_service()==OK
                    elif case=="managed-wrong-owner":
                        # Mutating the returned proposal cannot change the opaque
                        # service plan. Publish an independently wrong lease.
                        g.lease+=1;configure(g,r);n=len(c.grant_writes);activate(DENIED,2)
                        assert len(c.grant_writes)==n
                        g,r=issue(2);configure(g,r);activate(OK);assert c.finish()==OK and c.close_service()==OK
                    elif case=="managed-stale-receipt":
                        current=c.store.update(c.old.receipt,{"EXTERNAL.TXT":b"new"})
                        n=len(c.grant_writes);activate(DENIED,4);assert len(c.grant_writes)==n
                        assert c.store.read()==current
                        g,r=issue(2);configure(g,r);activate(OK);assert c.finish()==OK and c.close_service()==OK
                    elif case=="managed-new-boot":
                        activate(OK);assert c.finish()==OK
                        boot=c.boot;assert c.close_service()==OK
                        c.c.create_journal=0
                        assert lib.atlas_file_hps_service_open_managed(C.byref(c.c),C.byref(c.service))==OK
                        c.boot=c.j.snapshot()["boot"];assert c.boot==boot+1
                        assert c.finish()==OK
                        g,r=issue(1,c.boot);configure(g,r);activate(OK);assert c.finish()==OK and c.close_service()==OK
                    elif case=="managed-cancel-loss":
                        c.grant_fault=lambda k,r,v:(v&~0x40,) if k=="R" and r==1 else None
                        assert lib.atlas_file_hps_owner_cancel(C.byref(plan))==NEEDS and not plan
                        c.grant_fault=None
                        assert lib.atlas_file_hps_owner_prepare(c.service,7,C.byref(extra))==DENIED and not extra
                        assert len(c.grant_writes)==n and c.close_service()==OK
                    else:
                        jr=c.root/"journal";detached=c.root/"detached";jr.rename(detached);jr.mkdir(mode=0o700)
                        activate(DENIED,18);assert len(c.grant_writes)==n
                        jr.rmdir();detached.rename(jr)
                        assert lib.atlas_file_hps_owner_prepare(c.service,7,C.byref(extra))==DENIED and not extra
                    report[case]={"actual_boot_lease":True,"direct_ingress_denied":True,"pending_exclusive":True,"actual_wire_grant":case not in ("managed-root-loss","managed-cancel-loss")}
                    print("PASS service",case,report[case],flush=True);continue
                elif case=="startup":
                    c.bind();assert link.op(52)["data"]==1
                    assert c.finish()==OK and not link.op(52)["data"]
                    c.bind(expected=DENIED) # stale lease
                    c.bind(lease=2);assert c.finish()==OK and c.j.snapshot()["phase"]==CLEAR
                    assert c.close_service()==OK and not c.service
                elif case=="changed-generation":
                    current=c.store.update(c.old.receipt,{"EXTERNAL.TXT":b"new"})
                    c.bind(expected=DENIED,wrong_witness=True)
                    assert not link.op(52)["data"] and not any(reg==16 for reg,val in c.grant_writes)
                    assert c.store.read()==current and c.close_service()==OK
                    report[case]={"wire_ops":c.bus.ops,"grant_go_count":0,"independent_receipt_denied":True}
                    print("PASS service",case,report[case],flush=True);continue
                elif case in ("lost-go","lost-ack"):
                    hit=[]
                    def fail(kind,reg,value):
                        if not hit and kind=="W" and reg==(16 if case=="lost-go" else 17):
                            hit.append(1);return -1
                    c.grant_fault=fail;c.bind(expected=FAULT);c.grant_fault=None
                    assert hit and not link.op(52)["data"]
                    assert sum(reg==16 for reg,val in c.grant_writes)==1
                    assert c.finish()==OK and c.close_service()==OK
                else:
                    c.bind();assert link.op(52)["data"]==1
                    path=c.root/("store" if case=="mount-loss" else "journal")
                    original=c.root/"detached";path.rename(original);path.mkdir(mode=0o700)
                    (path/"sentinel").write_bytes(b"untouched")
                    assert c.pump() in (FAULT,NEEDS)
                    assert not link.op(52)["data"]
                    assert (path/"sentinel").read_bytes()==b"untouched" and len(list(path.iterdir()))==1
                    # Restored path does not requalify the sticky witness.
                    (path/"sentinel").unlink();path.rmdir();original.rename(path)
                    assert c.bind(lease=2,expected=DENIED)==DENIED
                    if case=="mount-loss":assert c.close_service()==OK
                    else:assert c.close_service()==NEEDS and c.service and c.close_service(retain=1)==NEEDS and not c.service
                assert c.store.read()==c.old
                report[case]={"wire_ops":c.bus.ops,"grant_go_count":sum(reg==16 for reg,val in c.grant_writes),"unchanged":True}
                print("PASS service",case,report[case],flush=True)
            finally:c.close()
    if a.report:a.report.write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":main()
