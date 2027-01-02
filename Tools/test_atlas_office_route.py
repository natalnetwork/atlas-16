"""Office ADC1-v2 jobs over real synchronous RTL AFSB and C durable store.
Private observed native scope is a fixture from actual round-trip streams;
no real board, device, or guest file authority.
"""
import argparse,ctypes as C,errno,hashlib,struct,subprocess,tempfile,os
from pathlib import Path
from test_atlas_office_wire import PIN,Observed,Observe,Provider,frame,reply
from test_atlas_office_projection_store import samples
from test_atlas_file_supervisor import Scenario,Backend,Transport,OK,WAIT,FAULT,DENIED,NEEDS
from test_atlas_file_transport import RTL,IDLE
from test_atlas_file_rpc import ROOT,Rcp,Ingress,CODE,OUT,Result,rcp,build_image,PHASE
from test_atlas_file_journal import CLEAR,RESOLVED,PENDING,PROPOSED
from test_atlas_file_store import load
P=C.c_void_p
class Job(C.Structure):
    _fields_=[('id',C.c_uint64),('ingress',Ingress),('prior',Rcp),('epoch',C.c_uint32),('version',C.c_uint32),
              ('session',C.c_uint16),('freeze_epoch',C.c_uint16),('profile',C.c_uint8),('name',C.c_char*17),
              ('replace',C.c_uint8),('result',Result)]
def library(d,extra=()):
    src=ROOT/'Software/tools';so=d/'route.so'
    names=('atlas_file_journal.c','atlas_file_rpc.c','atlas_file_durable.c','atlas_file_store.c','atlas_document_capture.c','atlas_app_state_codec.c','atlas_app_state_capture.c','atlas_office_ingest.c','atlas_office_wire.c','atlas_office_route.c','atlas_file_supervisor.c')+tuple(extra)
    subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-pthread','-I',str(src),*[os.environ.get('ATLAS_OFFICE_ROUTE_SOURCE',str(src/x)) if x=='atlas_office_route.c' else str(src/x) for x in names],'-lcrypto','-o',str(so)],check=True)
    l=load(so)
    l.atlas_sup_create.argtypes=[P,C.POINTER(Backend),C.POINTER(Transport),C.c_uint32];l.atlas_sup_create.restype=P
    l.atlas_sup_destroy.argtypes=[P];l.atlas_sup_destroy.restype=None
    l.atlas_sup_bind.argtypes=[P,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint16)]
    l.atlas_sup_pump.argtypes=[P,C.c_uint64];l.atlas_sup_finish.argtypes=[P]
    l.atlas_sup_recover.argtypes=[P,C.POINTER(C.c_uint8),C.POINTER(Rcp)]
    for x in ('bind','pump','finish','recover'):getattr(l,'atlas_sup_'+x).restype=C.c_int
    l.atlas_office_route_create.argtypes=[C.c_uint8,C.POINTER(C.c_uint8),C.POINTER(Provider)];l.atlas_office_route_create.restype=P
    l.atlas_office_route_attach.argtypes=[P,P];l.atlas_office_route_attach.restype=C.c_int
    l.atlas_office_job_select.argtypes=[P,C.c_uint64,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32,C.c_uint32,C.c_uint16,C.c_uint16,C.c_char_p,C.c_int];l.atlas_office_job_select.restype=C.c_uint16
    l.atlas_office_job_run.argtypes=[P,C.c_uint64,C.c_uint64];l.atlas_office_job_run.restype=C.c_uint16
    l.atlas_office_job_result.argtypes=[P,C.c_uint64,C.POINTER(Job)];l.atlas_office_job_result.restype=C.c_uint16
    l.atlas_office_job_ack.argtypes=[P,C.c_uint64];l.atlas_office_job_ack.restype=C.c_int
    l.atlas_office_route_destroy.argtypes=[P];l.atlas_office_route_destroy.restype=None
    return l
def main():
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('db',type=Path);p.add_argument('db2',type=Path);p.add_argument('--native-streams',nargs=3,type=Path,required=True);p.add_argument('--iverilog-root',type=Path,required=True);a=p.parse_args()
    models=[]
    for profile,((name,image,state,payload,kind),path) in enumerate(zip(samples((a.sheet,a.db,a.db2)),a.native_streams),1):
        raw=path.read_bytes();assert raw==image+state;models.append((profile,name,raw,payload,kind))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);l=library(d);iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';h=ROOT/'Hardware';exe=d/'rtl'
        subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_file_transport_cosim','-o',str(exe),str(h/'atlas_file_transport.sv'),str(h/'tb_atlas_file_transport_cosim.sv')],check=True)
        cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)];pin=(C.c_uint8*32).from_buffer_copy(PIN);checks=0
        class Case:
            def __init__(self,label,model,hook=None):
                self.profile,self.name,self.raw,self.payload,self.kind=model;self.total=len(self.raw)
                self.rtl=RTL(cmd);self.c=Scenario(l,d/label,self.rtl,hook)
                self.o=Observed()
                @Observe
                def obs(_,out):out[0]=self.o;return 0
                self.cb=obs;self.p=Provider(None,obs);self.route=l.atlas_office_route_create(self.profile,pin,C.byref(self.p))
                assert self.route and l.atlas_office_route_attach(self.route,self.c.s)==OK
                assert self.c.finish()==OK and self.c.bind()[0]==OK
                self.g=self.c.g;self.r=rcp(self.c.old.receipt);self.ep=self.c.epoch
                self.o=Observed(self.g,self.r,pin,self.ep,7,0,5,6,self.total,512,self.profile,1,2,1,1,1,1,0)
            def select(self,id=1,version=7,session=5,freeze=6,name=None,replace=0,g=None,r=None,epoch=None):
                return l.atlas_office_job_select(self.route,id,C.byref(g or self.g),C.byref(r or self.r),self.ep if epoch is None else epoch,version,session,freeze,(name or self.name).encode(),replace)
            def rebind(self,lease):
                assert self.c.bind(lease)[0]==OK
                self.g=self.c.g;self.r=rcp(self.c.store.read().receipt);self.ep=self.c.epoch
                self.o=Observed(self.g,self.r,pin,self.ep,7,0,5,6,self.total,512,self.profile,1,2,1,1,1,1,0)
            def run(self,id=1):
                self.c.t+=1;return l.atlas_office_job_run(self.route,id,self.c.t)
            def result(self,want,id=1):
                z=Job();C.memset(C.byref(z),0x5a,C.sizeof(z));old=bytes(z)
                assert l.atlas_office_job_result(self.route,id,C.byref(z))==CODE[want]
                if want!='OK':assert bytes(z)==old
                return z
            def packet(self,off,part=b'',op=1):
                return frame(self.g,self.ep,7,6,self.total,off,5,6,self.profile,part,op)
            def submit(self,q,want=OK):
                nonlocal checks
                self.c.a.reads.clear();self.c.a.writes.clear()
                assert self.c.a.rtl.fill(q)['req'];assert self.c.pump()==want;checks+=1
                if want==OK:assert bytes(self.c.a.reads)==q;return bytes(self.c.a.writes)
                assert self.c.store.read()==self.c.old;return None
            def consume(self):
                got=b''.join(struct.pack('<H',self.c.a.rtl.op(3)['cdata']) for _ in range(62))
                assert got==self.c.a.writes and self.c.a.rtl.op(1,3)['state']==IDLE;return got
            def stream(self):
                for off in range(0,self.total,512):
                    part=self.raw[off:off+512];self.o.offset=off;self.o.count=len(part)
                    out=self.submit(self.packet(off,part));assert self.consume()==out
                    done=off+len(part)==self.total
                    reply(out,self.g,self.r,self.ep,7,6,self.total,off+len(part),5,6,self.profile,2 if done else 1,self.kind if done else 0,len(self.payload) if done else 0,hashlib.sha256(self.payload).digest() if done else bytes(32),1)
                self.o.scope=2;self.o.marker=self.o.frozen=0;self.o.scrubbed=1;self.o.offset=self.total;self.o.count=0
            def release(self):
                out=self.submit(self.packet(self.total,b'',2))
                reply(out,self.g,self.r,self.ep,7,6,self.total,self.total,5,6,self.profile,3,self.kind,len(self.payload),hashlib.sha256(self.payload).digest(),2)
                return out
            def ack(self,id=1):return l.atlas_office_job_ack(self.route,id)
            def close(self):
                self.c.close();l.atlas_office_route_destroy(self.route);self.rtl.close()
        for model in models:
            c=Case('normal'+str(model[0]),model)
            try:
                assert c.select(name='WRONG.TXT')==CODE['BAD_NAME'] and c.select(name='../BAD.ASH')==CODE['BAD_NAME']
                badr=Rcp.from_buffer_copy(bytes(c.r));badr.digest[0]^=1
                assert c.select(r=badr)==CODE['STALE_GRANT'] and c.select(epoch=c.ep+1)==CODE['STALE_GRANT']
                assert c.select(g=Ingress(c.g.boot,c.g.lease,c.g.owner+1))==CODE['STALE_GRANT']
                assert c.select()==0 and c.select(2)==CODE['BUSY']
                assert c.run()==CODE['INCOMPLETE'];c.result('INCOMPLETE');c.stream()
                assert c.run()==CODE['INCOMPLETE'];out=c.release()
                c.o.scope=3;c.o.exclusive=0
                assert c.run()==CODE['INCOMPLETE'] and c.c.store.read()==c.c.old # actual ACK not consumed
                assert c.consume()==out;c.o.scope=4;assert c.run()==CODE['INCOMPLETE']
                c.o.scope=3;assert c.run()==0
                j=c.result('OK');assert j.result.code==0 and j.profile==c.profile and j.session==5 and j.freeze_epoch==6
                assert bytes(j.name).decode()==c.name and c.c.store.read().image==build_image({'OLD.TXT':b'a',c.name:c.payload})
                assert c.run()==CODE['TERMINAL'] and c.c.store.read().receipt.generation==1 and c.c.store.read_retained(c.c.old.receipt)==c.c.old
                assert c.ack()==OK and c.c.j.snapshot()['phase']==CLEAR
                assert c.select()==CODE['STALE_TRANSACTION']
            finally:c.close()
        # Rebinding is explicit. Existing destination must not be
        # overwritten without the trusted replace policy.
        c=Case('replace',models[0])
        try:
            assert c.select()==0;c.stream();out=c.release();assert c.consume()==out;c.o.scope=3;c.o.exclusive=0;assert c.run()==0
            assert c.ack()==OK;one=c.c.store.read()
            c.rebind(2);assert c.select(2)==0;c.stream();out=c.release();assert c.consume()==out;c.o.scope=3;c.o.exclusive=0
            assert c.run(2)==CODE['EXISTS'] and c.c.store.read()==one
            assert c.result('OK',2).result.code==CODE['EXISTS'] and c.ack(2)==OK
            c.rebind(3);assert c.select(3,replace=1)==0;c.stream();out=c.release();assert c.consume()==out;c.o.scope=3;c.o.exclusive=0
            assert c.run(3)==0 and c.c.store.read().image==one.image and c.ack(3)==OK
        finally:c.close()
        # Persistent sector write IO error is a known unchanged outcome.
        def fail_write(_,kind,phase,lba,attempt):
            return errno.EIO if kind==2 and lba==3 else 0
        c=Case('sector-write-failure',models[1],fail_write)
        try:
            assert c.select()==0;c.stream();out=c.release();assert c.consume()==out;c.o.scope=3;c.o.exclusive=0
            assert c.run()!=0;z=c.result('OK')
            assert z.result.code==CODE['WRITE_IO'] and z.result.outcome==OUT['UNCHANGED'] and z.result.lba==3 and c.c.store.read()==c.c.old
            assert c.run()==CODE['TERMINAL'] and c.ack()==OK
        finally:c.close()
        c=Case('wrong-job-session',models[0])
        try:
            assert c.select(session=6)==0;c.submit(c.packet(0,c.raw[:512]),FAULT)
            assert c.result('OK').result.code==CODE['STALE_GRANT'] and c.ack()==OK
        finally:c.close()
        c=Case('no-job',models[0])
        try:c.submit(c.packet(0,c.raw[:512]),FAULT);assert c.c.finish()==OK
        finally:c.close()
        c=Case('lost-release',models[0])
        try:
            assert c.select()==0;c.stream()
            def cut(_,act,s):
                if act==6:return -1
            c.c.a.fault=cut;c.submit(c.packet(c.total,b'',2),FAULT);c.c.a.fault=None
            assert c.result('OK').result.code==CODE['STALE_GRANT'] and c.ack()==OK
        finally:c.close()
        c=Case('guest-afw',models[0])
        try:
            assert c.select()==0;c.submit(c.c.packet(1,name=b'X.BIN',offset=1,payload=hashlib.sha256(b'X').digest()),FAULT)
            assert c.result('OK').result.code==CODE['STALE_GRANT'] and c.ack()==OK
        finally:c.close()
        hit=[]
        def hook(_,kind,phase,lba,attempt):
            if kind==0 and phase==PHASE['pointer-replaced'] and not hit:hit.append(True);return errno.EIO
            return 0
        c=Case('unknown',models[2],hook)
        try:
            assert c.select()==0;c.stream();out=c.release();assert c.consume()==out;c.o.scope=3;c.o.exclusive=0
            assert c.run()!=0;z=c.result('OK');assert hit and z.result.outcome==OUT['UNKNOWN'] and c.c.j.snapshot()['phase']==PENDING
            assert c.ack()==NEEDS and c.run()==CODE['TERMINAL'] and bytes(c.result('OK'))==bytes(z)
            assert c.c.recover()[:2]==(OK,PROPOSED);assert bytes(c.result('OK'))==bytes(z)
            assert c.ack()==OK and c.c.store.read().image==build_image({'OLD.TXT':b'a',c.name:c.payload})
        finally:c.close()
        print('PASS',checks,'actual RTL mailbox results; three exact saves, replace policy, sector IO, wrong/no job, guest AFW, lost release and uncertain durable write')
if __name__=='__main__':main()
