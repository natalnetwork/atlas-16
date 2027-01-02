"""Private read-only OPEN over actual synchronous AFSB, guarded POSIX image.
Native commit/delivery witness is modeled; CPU consumer remains separate.
"""
import argparse, ctypes as C, errno, os, struct, subprocess, tempfile, zlib
from pathlib import Path
from test_atlas_office_open_wire import PIN, Observed, Observe, Provider, Result as Delivery, request, mutate
from test_atlas_office_projection_store import samples
from test_atlas_office_route import library
from test_atlas_file_supervisor import Scenario, OK, WAIT, FAULT
from test_atlas_file_transport import RTL, IDLE
from test_atlas_file_rpc import ROOT, Rcp, Ingress, CODE, OUT, Result, rcp
from test_atlas_file_journal import CLEAR
from test_atlas_file_store import HOOK
P=C.c_void_p
Guard=C.CFUNCTYPE(C.c_int,P,C.c_int)
class Job(C.Structure):
    _fields_=[('id',C.c_uint64),('ingress',Ingress),('prior',Rcp),('epoch',C.c_uint32),('version',C.c_uint32),
              ('session',C.c_uint16),('freeze_epoch',C.c_uint16),('profile',C.c_uint8),('name',C.c_char*17),
              ('result',Result),('delivery',Delivery)]
def bind(l):
    l.atlas_store_open_guarded.argtypes=[C.c_int,C.c_uint,P,C.c_size_t,P,C.c_size_t,HOOK,P,Guard,P,C.POINTER(P)]
    l.atlas_store_open_guarded.restype=C.c_uint16
    for name,types,ret in [
        ('route_create',[C.c_uint8,P,P,C.c_size_t,P,C.POINTER(Provider)],P),
        ('route_attach',[P,P],C.c_int),('job_select',[P,C.c_uint64,C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32,C.c_uint32,C.c_uint16,C.c_uint16,C.c_char_p],C.c_uint16),
        ('job_run',[P,C.c_uint64],C.c_uint16),('job_result',[P,C.c_uint64,C.POINTER(Job)],C.c_uint16),
        ('job_ack',[P,C.c_uint64],C.c_int),('route_destroy',[P],None)]:
        fn=getattr(l,'atlas_office_open_'+name);fn.argtypes=types;fn.restype=ret
    return l
def main():
    ap=argparse.ArgumentParser();ap.add_argument('sheet',type=Path);ap.add_argument('db',type=Path);ap.add_argument('db2',type=Path);ap.add_argument('--iverilog-root',type=Path,required=True);a=ap.parse_args()
    models=list(samples((a.sheet,a.db,a.db2)))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);l=bind(library(d,('atlas_office_open_wire.c','atlas_office_open_route.c')))
        iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';h=ROOT/'Hardware';exe=d/'rtl'
        subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_file_transport_cosim','-o',str(exe),str(h/'atlas_file_transport.sv'),str(h/'tb_atlas_file_transport_cosim.sv')],check=True)
        cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)];pin=(C.c_uint8*32).from_buffer_copy(PIN);checks=0
        class Case:
            def __init__(self,label,p,contents=None,guarded=True):
                self.profile=p;self.name,self.image,self.state,self.payload,self.kind=models[p-1]
                self.total=len(self.state);self.crc=zlib.crc32(self.state);self.rtl=RTL(cmd)
                self.c=Scenario(l,d/label,self.rtl,files={'OLD.TXT':b'a',self.name:self.payload if contents is None else contents})
                path=self.c.root/'store';self.fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);self.enabled=True
                ident=os.fstat(self.fd)
                @Guard
                def guard(ctx,fd):
                    try:
                        x=os.fstat(fd);y=os.stat(path,follow_symlinks=False)
                        return 0 if self.enabled and (x.st_dev,x.st_ino)==(y.st_dev,y.st_ino)==(ident.st_dev,ident.st_ino) else errno.EACCES
                    except OSError:return errno.EACCES
                self.guard=guard;self.store=P()
                if guarded:assert l.atlas_store_open_guarded(self.fd,3,None,0,None,0,HOOK(),None,guard,None,C.byref(self.store))==0
                self.o=Observed()
                @Observe
                def observe(_,out):out[0]=self.o;return 0
                self.cb=observe;self.provider=Provider(None,observe)
                self.route=l.atlas_office_open_route_create(p,pin,self.image,len(self.image),self.store if guarded else self.c.b.s,C.byref(self.provider))
                assert self.route and l.atlas_office_open_route_attach(self.route,self.c.s)==OK
                assert self.c.finish()==OK and self.c.bind()[0]==OK
                self.g=self.c.g;self.r=rcp(self.c.old.receipt);self.ep=self.c.epoch
                self.reset()
            def reset(self):
                self.o=Observed(self.g,self.r,pin,self.ep,7,0,0,5,6,self.total,60,self.profile,1,2,1,1,1,1,0,0)
            def select(self,id=1,version=7,session=5,freeze=6,name=None):
                return l.atlas_office_open_job_select(self.route,id,C.byref(self.g),C.byref(self.r),self.ep,version,session,freeze,(name or self.name).encode())
            def run(self,id=1):return l.atlas_office_open_job_run(self.route,id)
            def result(self,want,id=1):
                z=Job();C.memset(C.byref(z),0x5a,C.sizeof(z));old=bytes(z)
                assert l.atlas_office_open_job_result(self.route,id,C.byref(z))==CODE[want]
                if want!='OK':assert bytes(z)==old
                return z
            def packet(self,off,op=1,crc=0):return request(self.g,self.ep,self.profile,7,5,6,self.total,off,6,op,crc)
            def submit(self,q,want=OK):
                nonlocal checks
                self.c.a.reads.clear();self.c.a.writes.clear();assert self.rtl.fill(q)['req']
                assert self.c.pump()==want;checks+=1
                assert self.c.store.read()==self.c.old
                if want==OK:assert bytes(self.c.a.reads)==q;return bytes(self.c.a.writes)
                assert not self.c.a.writes or self.c.a.fault is not None
            def consume(self):
                got=b''.join(struct.pack('<H',self.rtl.op(3)['cdata']) for _ in range(62))
                assert got==self.c.a.writes and self.rtl.op(1,3)['state']==IDLE;return got
            def stream(self):
                for off in range(0,self.total,60):
                    self.o.offset=off;self.o.count=min(60,self.total-off)
                    q=self.submit(self.packet(off));assert self.consume()==q
                    n=self.o.count;assert q[60:120]==self.state[off:off+n].ljust(60,b'\0')
                    assert struct.unpack_from('<I',q,120)[0]==zlib.crc32(q[:120])
                self.o.scope=2;self.o.offset=self.total;self.o.count=0;self.o.crc_verified=1;self.o.candidate_crc=self.crc
            def commit(self,want=OK):
                q=self.submit(self.packet(self.total,2,self.crc),want)
                if want==OK:assert q[22]==3 and q[60:120]==bytes(60)
                return q
            def deliver(self):
                self.o.scope=3;self.o.current_bank=0;self.o.exclusive=self.o.receiving=0;self.o.scrubbed=1
            def ack(self,id=1):return l.atlas_office_open_job_ack(self.route,id)
            def close(self):
                self.c.close();l.atlas_office_open_route_destroy(self.route)
                if self.store:l.atlas_store_close(self.store)
                os.close(self.fd)
        for p in range(1,4):
            c=Case(f'normal{p}',p)
            try:
                assert c.select(name='../X.ASH')==CODE['BAD_NAME']
                assert c.select(name='MISSING.ASH' if p==1 else 'MISSING.ADB')==CODE['ACCESS']
                assert c.select()==0 and c.select(2)==CODE['BUSY']
                assert c.run()==CODE['INCOMPLETE'];c.result('INCOMPLETE')
                c.stream();assert c.run()==CODE['INCOMPLETE'];q=c.commit()
                c.deliver();assert c.run()==CODE['INCOMPLETE'] # even valid native witness cannot bypass mailbox ACK
                assert c.consume()==q;c.o.scope=4;c.o.exclusive=1;assert c.run()==CODE['INCOMPLETE']
                c.deliver();assert c.run()==0
                z=c.result('OK');assert z.result.code==0 and z.result.outcome==OUT['NONE']
                assert bytes(z.result.receipt)==bytes(c.r) and (z.delivery.length,z.delivery.kind,z.delivery.current_bank)==(c.total,c.kind,0)
                assert c.run()==CODE['TERMINAL'] and c.c.store.read()==c.c.old
                assert c.ack()==OK and c.c.j.snapshot()['phase']==CLEAR
                # Second job on explicitly rebound fresh lease, same untouched volume.
                assert c.c.bind(2)[0]==OK;c.g=c.c.g;c.ep=c.c.epoch;c.reset()
                assert c.select()==CODE['STALE_TRANSACTION'] and c.select(2)==0
                c.stream();q=c.commit();assert c.consume()==q;c.deliver();assert c.run(2)==0 and c.ack(2)==OK
                assert c.c.store.read()==c.c.old
            finally:c.close()
        for label,p,contents,guarded,want in [('short',1,b'bad',True,'BAD_LENGTH'),('bad',2,b'x'*26,True,'INVALID_REQUEST'),('unguarded',3,None,False,'ACCESS')]:
            c=Case(label,p,contents,guarded)
            try:assert c.select()==CODE[want];assert c.c.finish()==OK
            finally:c.close()
        for label,p in [('guard-lost',1),('wrong-version',2),('old-wire',3),('guest-afw',1),('lost-reply',2),('bad-delivered',3),('no-job',1)]:
            c=Case(label,p)
            try:
                if label=='no-job':
                    c.submit(c.packet(0),FAULT);assert c.c.finish()==OK;continue
                if label=='wrong-version':
                    assert c.select(version=8)==0;c.submit(c.packet(0),FAULT)
                else:
                    assert c.select()==0
                    if label=='guard-lost':c.stream();c.enabled=False;c.commit(FAULT)
                    elif label=='old-wire':c.submit(mutate(c.packet(0),4),FAULT)
                    elif label=='guest-afw':c.submit(c.c.packet(1,name=b'Z.TXT',offset=1,payload=bytes(32)),FAULT)
                    elif label=='lost-reply':
                        c.stream()
                        def cut(_,act,s):
                            if act==6:return -1
                        c.c.a.fault=cut;c.commit(FAULT);c.c.a.fault=None
                    else:
                        c.stream();q=c.commit();assert c.consume()==q;c.deliver();c.o.current_bank=1
                        assert c.run()==CODE['UNCERTAIN']
                z=c.result('OK');assert z.result.code==CODE['UNCERTAIN' if label in ('lost-reply','bad-delivered') else 'STALE_GRANT'] and z.result.outcome==OUT['NONE']
                assert c.c.store.read()==c.c.old and c.ack()==OK
            finally:c.close()
        print(f'PASS {checks} real synchronous AFSB frames; 6 guarded read-only OPEN jobs, unchanged generations, ACK/bank/guard/job/AFW rejection')
if __name__=='__main__':main()
