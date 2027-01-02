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
from test_atlas_native_office_selection import Notice,Source,View,OBS
from test_atlas_native_office_dialog_choice import Result as ChoiceResult,ChoiceSource,CHOICE
HOT_PIN=bytes.fromhex('8630e6b6a736b2ebeb81b66757e94bda4607b0843d39905b4aaf361daa27be02')
class DispatchContext(C.Structure):
    _fields_=[('notice',Notice),('ticket',C.c_uint32),('ingress',Ingress),('receipt',Rcp),('epoch',C.c_uint32),('version',C.c_uint32),('session',C.c_uint16),('freeze',C.c_uint16)]+[(n,C.c_uint8)for n in ('clean','result_closed','rearmed','notice_pending','grant_live')]
DISPATCH_OBS=C.CFUNCTYPE(C.c_int,C.c_void_p,C.POINTER(C.c_uint8),C.POINTER(DispatchContext))
REVOKE=C.CFUNCTYPE(None,C.c_void_p)
class DispatchIo(C.Structure):_fields_=[('context',C.c_void_p),('observe',DISPATCH_OBS),('revoke',REVOKE)]
P=C.c_void_p
OREAD=C.CFUNCTYPE(C.c_int,P,C.c_uint,C.POINTER(C.c_uint32))
OWRITE=C.CFUNCTYPE(C.c_int,P,C.c_uint,C.c_uint32)
class OfferBus(C.Structure):_fields_=[('context',P),('read',OREAD),('write',OWRITE)]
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
    ap=argparse.ArgumentParser();ap.add_argument('sheet',type=Path);ap.add_argument('db',type=Path);ap.add_argument('db2',type=Path);ap.add_argument('--iverilog-root',type=Path,required=True);ap.add_argument('--dispatch',action='store_true');ap.add_argument('--aon1-fixture',action='store_true');ap.add_argument('--export-offer',action='store_true');a=ap.parse_args();assert not a.aon1_fixture or a.dispatch;assert not a.export_offer or a.aon1_fixture
    from atlas_native_office_open_actor_link import PIN as AON_PIN
    dispatch_pin=bytes.fromhex(AON_PIN) if a.aon1_fixture else HOT_PIN
    session,freeze=(7,7) if a.export_offer else (5,6)
    dispatch_create='atlas_office_open_dispatch_create'+('_aon1_fixture' if a.aon1_fixture else '')
    models=list(samples((a.sheet,a.db,a.db2)))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);l=bind(library(d,('atlas_office_open_wire.c','atlas_office_open_route.c')+(('atlas_native_office_selection.c','atlas_native_office_dialog_choice.c',os.environ.get('ATLAS_OFFICE_OPEN_DISPATCH_SOURCE','atlas_office_open_dispatch.c')) if a.dispatch else ())))
        iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl';h=ROOT/'Hardware';exe=d/'rtl'
        subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_file_transport_cosim','-o',str(exe),str(h/'atlas_file_transport.sv'),str(h/'tb_atlas_file_transport_cosim.sv')],check=True)
        cmd=[str(iv/'bin/vvp'),'-M',str(ivl),str(exe)];pin=(C.c_uint8*32).from_buffer_copy(dispatch_pin if a.dispatch else PIN);checks=0
        class Case:
            def __init__(self,label,p,contents=None,guarded=True,route_pin=None):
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
                self.route=l.atlas_office_open_route_create(p,route_pin if route_pin is not None else pin,self.image,len(self.image),self.store if guarded else self.c.b.s,C.byref(self.provider))
                assert self.route and l.atlas_office_open_route_attach(self.route,self.c.s)==OK
                assert self.c.finish()==OK and self.c.bind()[0]==OK
                self.g=self.c.g;self.r=rcp(self.c.old.receipt);self.ep=self.c.epoch
                self.reset()
            def reset(self):
                self.o=Observed(self.g,self.r,pin,self.ep,7,0,0,session,freeze,self.total,60,self.profile,1,2,1,1,1,1,0,0)
            def select(self,id=1,version=7,session=5,freeze=6,name=None):
                return l.atlas_office_open_job_select(self.route,id,C.byref(self.g),C.byref(self.r),self.ep,version,session,freeze,(name or self.name).encode())
            def run(self,id=1):return l.atlas_office_open_job_run(self.route,id)
            def result(self,want,id=1):
                z=Job();C.memset(C.byref(z),0x5a,C.sizeof(z));old=bytes(z)
                assert l.atlas_office_open_job_result(self.route,id,C.byref(z))==CODE[want]
                if want!='OK':assert bytes(z)==old
                return z
            def packet(self,off,op=1,crc=0):return request(self.g,self.ep,self.profile,7,session,freeze,self.total,off,6,op,crc)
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
        if a.dispatch:
            for name,args,ret in (
                ('atlas_office_selection_create',[P,C.POINTER(Source),C.c_uint64,C.c_uint64],P),
                ('atlas_office_selection_begin',[P,C.POINTER(Rcp),C.POINTER(View)],C.c_uint16),
                ('atlas_office_selection_destroy',[P],None),
                ('atlas_office_dialog_choice_create',[P,C.POINTER(ChoiceSource)],P),
                ('atlas_office_dialog_choice_issue',[P,C.c_uint32,C.c_uint32,C.c_uint16,P,C.c_size_t],C.c_uint16),
                ('atlas_office_dialog_choice_destroy',[P],None),
                (dispatch_create,[P,P,C.POINTER(DispatchIo)],P),
                ('atlas_office_open_dispatch_resolve',[P,C.c_uint32,C.c_uint32],C.c_uint16),
                ('atlas_office_open_dispatch_launch',[P,C.c_uint32,C.c_uint32,C.POINTER(C.c_uint64)],C.c_uint16),
                ('atlas_office_open_dispatch_launch_offer_aon1_fixture',[P,C.c_uint32,C.c_uint32,C.POINTER(C.c_uint64),C.POINTER(DispatchContext)],C.c_uint16),
                ('atlas_office_open_dispatch_create',[P,P,C.POINTER(DispatchIo)],P),
                ('atlas_office_open_dispatch_launch_window_aon1_fixture',[P,C.c_uint32,C.c_uint32,C.POINTER(OfferBus),C.c_uint,C.POINTER(C.c_uint64)],C.c_uint16),
                ('atlas_office_open_dispatch_destroy',[P],None),
                ('atlas_sup_withdraw',[P],C.c_int)):
                f=getattr(l,name);f.argtypes=args;f.restype=ret
            class DispatchCase:
                def __init__(self,label,p,save=0,cancel=0,wrong_route=False,contents=None):
                    other=(C.c_uint8*32).from_buffer_copy(PIN) if wrong_route else None
                    self.base=Case(label,p,contents,route_pin=other);c=self.base;self.revokes=0;self.calls=0;self.pending=True;self.ready=False;self.fault=None
                    self.n=Notice(c.g.boot,88,7,c.g.owner,9,p,2,1,save)
                    self.result=ChoiceResult(7,11,c.g.owner,511 if cancel else 0,p,2,1,save,cancel)
                    self.o=DispatchContext(self.n,11,c.g,c.r,c.ep,7,session,freeze,1,1,1,0,1)
                    @OBS
                    def notice(_,serial,out):
                        if not self.pending or serial not in (0,self.n.serial):return 0
                        out[0]=self.n;return 1
                    @CHOICE
                    def result(_,serial,ticket,out):
                        if not self.pending or (serial,ticket)!=(7,11):return 0
                        out[0]=self.result;return 1
                    @DISPATCH_OBS
                    def observe(_,rom,out):
                        self.calls+=1
                        if bytes(rom[:32])!=dispatch_pin:return -1
                        if self.fault=='ambiguous':return -1
                        if not self.ready:return 0
                        out[0]=self.o
                        if self.fault=='torn' and self.calls%2==0:out.contents.version+=1
                        return 1
                    @REVOKE
                    def revoke(_):self.revokes+=1;l.atlas_sup_withdraw(c.c.s)
                    self.ns=Source(None,notice);self.cs=ChoiceSource(None,result);self.io=DispatchIo(None,observe,revoke)
                    self.b=l.atlas_office_selection_create(c.store,C.byref(self.ns),self.n.boot,self.n.generation);assert self.b
                    view=View();assert l.atlas_office_selection_begin(self.b,C.byref(c.r),C.byref(view))==0
                    self.d=l.atlas_office_dialog_choice_create(self.b,C.byref(self.cs));assert self.d
                    page=C.create_string_buffer(208);assert l.atlas_office_dialog_choice_issue(self.d,7,11,0,page,208)==0
                    self.x=getattr(l,dispatch_create)(self.d,c.route,C.byref(self.io));assert self.x
                def resolve(self,want='OK'):
                    assert l.atlas_office_open_dispatch_resolve(self.x,7,11)==CODE[want]
                def launch(self,want,serial=7,ticket=11):
                    out=C.c_uint64(0xdeadbeef)
                    if a.export_offer:
                        offer=DispatchContext();C.memset(C.byref(offer),0xa5,C.sizeof(offer))
                        rc=l.atlas_office_open_dispatch_launch_offer_aon1_fixture(self.x,serial,ticket,C.byref(out),C.byref(offer))
                        assert bytes(offer)==(bytes(self.o) if want=='OK' else bytes(C.sizeof(offer))),(want,rc)
                    else:rc=l.atlas_office_open_dispatch_launch(self.x,serial,ticket,C.byref(out))
                    assert rc==CODE[want],(want,rc)
                    assert out.value==((7<<32)|11 if want=='OK' else 0);return out.value
                def terminal(self):
                    self.pending=False;self.ready=True
                def close(self):
                    l.atlas_office_open_dispatch_destroy(self.x);l.atlas_office_dialog_choice_destroy(self.d);l.atlas_office_selection_destroy(self.b)
                    self.base.close()
            for p in range(1,4):
                t=DispatchCase('dispatch-good'+str(p),p);c=t.base
                try:
                    t.launch('STALE_GRANT');t.resolve();t.launch('STALE_GRANT',ticket=12);t.launch('INCOMPLETE');assert c.run((7<<32)|11)==CODE['STALE_TRANSACTION']
                    t.terminal();job=t.launch('OK');t.launch('STALE_GRANT');assert not t.revokes
                    c.stream();q=c.commit();assert c.consume()==q;c.deliver();assert c.run(job)==0
                    z=c.result('OK',job);assert z.name.decode()==c.name and z.result.outcome==OUT['NONE'] and c.c.store.read()==c.c.old
                    assert c.ack(job)==OK
                finally:t.close()
            for name in ('save','cancel'):
                t=DispatchCase(name,1,save=int(name=='save'),cancel=int(name=='cancel'))
                try:t.resolve('EXISTS' if name=='save' else 'ABORTED');t.terminal();t.launch('STALE_GRANT');assert not t.revokes and t.base.c.store.read()==t.base.c.old
                finally:t.close()
            for name in ('owner','boot','generation','serial','ticket','profile','bank','mode','key_sequence','receipt','lease','epoch','version','session','freeze','notice_pending','grant_live','clean','result_closed','rearmed','torn','ambiguous','wrong-route','bad-file'):
                t=DispatchCase('dispatch-'+name,1,wrong_route=name=='wrong-route',contents=b'bad' if name=='bad-file' else None)
                try:
                    t.resolve();t.terminal()
                    if name in ('owner','boot','generation','serial','profile','bank','mode','key_sequence'):setattr(t.o.notice,name,getattr(t.o.notice,name)^1)
                    elif name=='receipt':t.o.receipt.digest[0]^=1
                    elif name=='lease':t.o.ingress.lease+=1
                    elif name=='epoch':t.o.epoch+=1
                    elif name in ('torn','ambiguous'):t.fault=name;t.calls=0
                    elif name not in ('wrong-route','bad-file'):setattr(t.o,name,0 if name!='notice_pending' else 1)
                    t.launch('BAD_LENGTH' if name=='bad-file' else 'STALE_GRANT');assert t.revokes==1
                    t.launch('STALE_GRANT');assert t.revokes==1 and t.base.c.store.read()==t.base.c.old
                finally:t.close()
            if a.export_offer:
                for name,field,value in [('wrong-native-session','session',6),('wrong-native-freeze','freeze',5),('oversize-version','version',32768)]:
                    t=DispatchCase(name,1)
                    try:t.resolve();t.terminal();setattr(t.o,field,value);t.launch('STALE_GRANT');assert t.revokes==1
                    finally:t.close()
                t=DispatchCase('legacy-cannot-export-new-offer',1)
                try:
                    old=l.atlas_office_open_dispatch_create(t.d,t.base.route,C.byref(t.io));assert old
                    offer=DispatchContext();C.memset(C.byref(offer),0xa5,C.sizeof(offer));out=C.c_uint64(123)
                    assert l.atlas_office_open_dispatch_launch_offer_aon1_fixture(old,7,11,C.byref(out),C.byref(offer))==CODE['INPUT'] and not out.value and bytes(offer)==bytes(C.sizeof(offer))
                    l.atlas_office_open_dispatch_destroy(old);assert not t.revokes
                finally:t.close()
                # Actual guarded selection + relative bus adversarial model.
                # The positive real register implementation is independently
                # exercised by the complete native --offer-window cosim.
                for fault in ('cap','status','stage-lost','stage-incomplete','go-lost','busy-timeout','bad-response','wrong-echo','second-echo','ack-lost','drain-timeout','ok'):
                    t=DispatchCase('window-'+fault,1);c=t.base
                    try:
                        t.resolve();t.terminal();writes=[];reads=[];echoes=[0]
                        @OREAD
                        def ore(_,reg,out):
                            reads.append(reg);n=len(writes)
                            if reg==0:out[0]=0 if fault=='cap' else 0x31474f41
                            elif reg==14:
                                echoes[0]+=1;out[0]=12 if fault=='wrong-echo' or (fault=='second-echo' and echoes[0]==2) else 11
                            elif reg==1:
                                if n==0:out[0]=16 if fault=='status' else 1
                                elif n==12:out[0]=0 if fault=='stage-incomplete' else 32
                                elif n==13:out[0]=2 if fault=='busy-timeout' else 16 if fault=='bad-response' else 12
                                elif n==14:out[0]=0 if fault=='drain-timeout' else 1
                                else:return -1
                            else:return -1
                            return 0
                        @OWRITE
                        def owr(_,reg,val):
                            writes.append((reg,val))
                            return -1 if (fault,reg) in (('stage-lost',7),('go-lost',14),('ack-lost',15)) else 0
                        io=OfferBus(None,ore,owr);out=C.c_uint64(123)
                        launch=l.atlas_office_open_dispatch_launch_window_aon1_fixture
                        rc=launch(t.x,7,11,C.byref(io),8,C.byref(out));job=(7<<32)|11
                        n=t.n;proof=t.o;identity=(((n.boot<<64|n.generation)<<16|n.owner)<<8|n.profile)
                        identity=((((identity<<8|n.mode)<<1|n.bank)<<1|n.save)<<32|n.serial)<<32|11
                        payload=(identity<<64|proof.ingress.lease)<<64|proof.epoch<<32|proof.version
                        expect=[(i+2,(payload>>(32*i))&0xffffffff) for i in range(12)]+[(14,11),(15,11)]
                        assert writes==expect[:len(writes)],(fault,writes,expect)
                        if fault=='ok':
                            assert rc==0 and out.value==job and not t.revokes and writes==expect
                            c.stream();q=c.commit();assert c.consume()==q;c.deliver();assert c.run(job)==0 and c.ack(job)==OK
                        else:
                            assert rc==CODE['STALE_GRANT'] and not out.value and t.revokes==1,(fault,rc,t.revokes)
                            if fault in ('cap','status'):assert not writes and c.run(job)==CODE['STALE_TRANSACTION']
                            else:
                                z=c.result('OK',job);assert z.result.code==CODE['STALE_GRANT'] and z.result.outcome==OUT['NONE'];assert c.ack(job)==OK
                            assert not c.c.a.reads and not c.c.a.writes
                        before=len(writes);out=C.c_uint64(123)
                        assert launch(t.x,7,11,C.byref(io),8,C.byref(out))==CODE['STALE_GRANT'] and not out.value and len(writes)==before
                        assert c.c.store.read()==c.c.old
                    finally:t.close()
                print('PASS AOG1 relative C driver: exact packing, 11 fault cases, no retry, 1 selected job / 6 AFSB frames')
                print('PASS actual selected typed C offer, 3 added native identity refusals and legacy factory rejection')
            print('PASS dispatch: 3 exact OPEN jobs, 2 terminal non-OPEN choices, 24 fault/replay cases,',checks,'actual AFSB frames')
            return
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
