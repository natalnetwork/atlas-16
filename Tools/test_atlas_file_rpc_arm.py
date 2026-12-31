"""Cortex-A9 QEMU end-to-end wire proof using actual POSIX backend callbacks.

Fixture IPC is explicitly test-only; the ARM core never sees the host directory
or a raw disk. Existing native ARM read-only provider pins the old generation
before the staged commit and then compares old/new/old bytes.
"""
import argparse,hashlib,os,struct,subprocess,tempfile
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,parse_image,FaultIO,TransactionError,Receipt,BOOT,LEASE,BEGIN,CHUNK,COMMIT,ABORT,STATUS,RELEASE,CODE,OUT,PHASE,req,decode,md
def ph(receipt):
    if receipt is None:return bytes(102)
    return struct.pack('<QI58s32s',receipt.generation,receipt.sectors,receipt.image_name.encode(),bytes.fromhex(receipt.sha256))
def unph(raw):
    generation,sectors,name,digest=struct.unpack('<QI58s32s',raw)
    return Receipt(generation,name.rstrip(b'\0').decode(),sectors,digest.hex())
def result(code='OK',outcome='NONE',receipt=None,phase='',lba=None,attempts=0,eno=0,affected=''):
    return struct.pack('<HBBBBHI17s',CODE.get(code,CODE['BACKEND_FAILURE']),OUT[outcome],PHASE.get(phase,0),attempts,0,eno or 0,0xffffffff if lba is None else lba,(affected or '').encode())+ph(receipt)

class Fixture:
    def __init__(self,cmd,store,boot=BOOT):
        self.p=subprocess.Popen([*cmd,f'{boot:x}'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
        self.store=store; self.boot=boot;self.owner=1;self.lease=LEASE;self.now=0;self.epoch=0
        self.saves=0;self.admits=0;self.inspects=0
    def read(self,n):
        b=bytearray()
        while len(b)<n:
            x=self.p.stdout.read(n-len(b))
            if not x:raise RuntimeError('fixture terminated: '+self.p.stderr.read().decode(errors='replace'))
            b.extend(x)
        return bytes(b)
    def write(self,b):
        view=memoryview(b)
        while view:
            n=self.p.stdin.write(view)
            if not n:raise RuntimeError('fixture pipe closed')
            view=view[n:]
        self.p.stdin.flush()
    def ingress(self,*,boot=None,lease=None,owner=None):return struct.pack('<QQH',self.boot if boot is None else boot,self.lease if lease is None else lease,self.owner if owner is None else owner)
    def recv(self,tag):
        while True:
            x=self.read(1)
            if x==tag:return
            if x==b'a':
                self.admits+=1;prior=unph(self.read(102));snap=self.store.read()
                if prior!=snap.receipt:self.write(struct.pack('<H',CODE['STALE_GENERATION']));continue
                names=[e.name.encode().ljust(17,b'\0') for e in parse_image(snap.image).entries]
                self.write(struct.pack('<H',0)+ph(snap.receipt)+struct.pack('<H',len(names))+b''.join(names));continue
            if x==b'w':
                self.saves+=1;prior=unph(self.read(102));name=self.read(17).rstrip(b'\0').decode();replace,n=struct.unpack('<BI',self.read(5));data=self.read(n)
                assert n<=4*1024*1024
                try:
                    snap=self.store.update(prior,{name:data},replace=bool(replace))
                    self.write(b'\0'+result(outcome='COMMITTED',receipt=snap.receipt))
                except TransactionError as e:self.write(b'\0'+result(e.kind,e.outcome,e.proposed,e.phase,e.lba,e.attempts,e.os_errno,e.affected_file))
                except Exception:self.write(b'\1')
                continue
            if x==b'i':
                self.inspects+=1
                try:self.write(b'\0'+result(receipt=self.store.read().receipt))
                except TransactionError as e:self.write(b'\0'+result(e.kind,'UNKNOWN',phase=e.phase,lba=e.lba,attempts=e.attempts,eno=e.os_errno,affected=e.affected_file))
                continue
            raise RuntimeError(f'unexpected test-fixture tag {x!r}')
    def bind(self,receipt=None):
        self.write(b'B'+self.ingress()+struct.pack('<Q',self.now)+ph(receipt or self.store.read().receipt))
        self.recv(b'b');c,epoch=struct.unpack('<HI',self.read(6))
        if c==0:self.epoch=epoch
        return c,epoch
    def wire(self,op,**kw):return req(op,**({'boot':self.boot,'epoch':self.epoch,'owner':self.owner}|kw))
    def raw(self,packet,ingress=None):
        self.write(b'X'+(self.ingress() if ingress is None else ingress)+struct.pack('<QI',self.now,len(packet))+packet)
        self.recv(b'x');return self.read(124)
    def reconcile(self):
        self.write(b'I');self.recv(b'x');return self.read(124)
    def revoke(self):
        self.write(b'R'+self.ingress());self.recv(b'r');return struct.unpack('<H',self.read(2))[0]
    def finish(self):
        self.write(b'Q');out,err=self.p.communicate(timeout=30);assert self.p.returncode==0,(out,err)
def scenario(cmd,media,root):
    root.mkdir();io=FaultIO();store=GenerationStore.initialize(root/'store',build_image({'A.TXT':b'original'}),io=io);old=store.read()
    f=Fixture(cmd,store);trace=hashlib.sha256();frames=0
    def call(op=None,packet=None,expected='OK',outcome=None,ingress=None,**kw):
        nonlocal frames
        raw=f.raw(f.wire(op,**kw) if packet is None else packet,ingress)
        r=decode(raw);trace.update(raw);frames+=1;assert r['code']==expected,r
        if outcome:assert r['outcome']==outcome,r
        return r
    def rec(expected):
        nonlocal frames
        a=f.reconcile();trace.update(a);frames+=1;r=decode(a);assert r['outcome']==expected,r
    def binder(receipt=None,expected=0):
        c,e=f.bind(receipt);assert c==expected,(c,e);trace.update(struct.pack('<HI',c,e))
    def fill(name,data,replace=False):
        t=call(BEGIN,name=name.encode(),offset=len(data),payload=md(data),flags=int(replace))['txid']
        for i in range(0,len(data),512):
            q=call(CHUNK,txid=t,offset=i,payload=data[i:i+512]);assert q['got']==min(i+512,len(data))
        return t
    try:
        binder();data=bytes(range(256))*16384
        # Independently compiled production C read-only provider remains
        # open across actual full-size generation publication.
        oldpath=store.root/old.receipt.image_name
        reader=subprocess.Popen([*media,str(oldpath)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            assert reader.stdout.readline()==b'READY\n'
            t=call(BEGIN,name=b'DOC.ODT',offset=len(data),payload=md(data))['txid']
            for i in range(0,len(data),512):
                q=call(CHUNK,txid=t,offset=i,payload=data[i:i+512]);assert q['got']==min(i+512,len(data))
                if i%131072==0:
                    rr=call(CHUNK,txid=t,offset=i,payload=data[i:i+512]);assert q==rr
            # Actual malformed and foreign ingress frames while staging.
            p=f.wire(COMMIT,txid=t);call(packet=p[:-1],expected='BAD_FRAME')
            call(packet=p,expected='STALE_GRANT',ingress=f.ingress(lease=LEASE+1))
            p=bytearray(p);p[-1]^=1;call(packet=bytes(p),expected='BAD_FRAME')
            assert store.read()==old
            r=call(COMMIT,txid=t,outcome='COMMITTED');assert f.saves==1 and f.inspects==1
            assert call(COMMIT,txid=t,outcome='COMMITTED')==r and f.saves==1
            new=store.read();newpath=store.root/new.receipt.image_name
            got,err=reader.communicate((str(newpath)+'\n').encode(),timeout=60)
            assert reader.returncode==0,err
            assert got==old.image+new.image+old.image
        finally:
            if reader.poll() is None:reader.kill();reader.wait()
        call(RELEASE,txid=t);binder(old.receipt,CODE['STALE_GENERATION']);binder()
        t=fill('EMPTY.TXT',b'');call(COMMIT,txid=t,outcome='COMMITTED');call(RELEASE,txid=t);binder()
        t=fill('A.TXT',b'changed',True);io.fault='image-synced'
        # Store classifies the exact pre-commit injected event, independent of CPU;
        # use its actual code, which is an I/O failure and UNCHANGED.
        a=f.raw(f.wire(COMMIT,txid=t));trace.update(a);frames+=1;r=decode(a);assert r['outcome']=='UNCHANGED' and r['code']!='OK',r
        call(COMMIT,txid=t,expected=r['code'],outcome='UNCHANGED');call(RELEASE,txid=t);io.fault=None;binder()
        t=fill('A.TXT',b'replaced',True);io.fault='pointer-replaced'
        a=f.raw(f.wire(COMMIT,txid=t));trace.update(a);frames+=1;r=decode(a);assert r['outcome']=='UNKNOWN',r
        call(COMMIT,txid=t,expected=r['code'],outcome='UNKNOWN');call(RELEASE,txid=t,expected='UNCERTAIN')
        io.fault=None;rec('PROPOSED_VISIBLE');call(COMMIT,txid=t,expected=r['code'],outcome='UNKNOWN');call(RELEASE,txid=t);binder()
        t=call(BEGIN,name=b'X.TXT',offset=1,payload=md(b'x'))['txid'];f.now=10000
        call(STATUS,txid=t,expected='EXPIRED');binder()
        t=fill('ABORT.TXT',b'x');call(ABORT,txid=t,expected='ABORTED',outcome='UNCHANGED');call(RELEASE,txid=t)
        assert f.saves==4 and f.inspects==3,(f.saves,f.inspects)
        assert store.read_retained(old.receipt)==old
        final=store.read();status=dict(frames=frames,wire_sha256=trace.hexdigest(),image_sha256=final.receipt.sha256,accepted_payload_bytes=len(data),old_new_old_bytes=len(got),backend_save_calls=f.saves,backend_inspect_calls=f.inspects,backend_admission_calls=f.admits)
        f.finish();return status
    finally:
        if f.p.poll() is None:f.p.kill();f.p.wait()
def main():
    p=argparse.ArgumentParser();p.add_argument('--cc',required=True);p.add_argument('--qemu-arm',required=True);p.add_argument('--sysroot',required=True);p.add_argument('--report',type=Path);p.add_argument('--sanitize-host',action='store_true');a=p.parse_args()
    root=Path(a.sysroot).resolve()
    env=dict(os.environ,LD_LIBRARY_PATH=str(root/'usr/lib/x86_64-linux-gnu')+':'+os.environ.get('LD_LIBRARY_PATH',''))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-pthread']
        arm_flags=['-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','-static','-I'+str(root/'usr/include'),'-I'+str(root/'usr/include/arm-linux-gnueabihf'),'-L'+str(root/'usr/lib/arm-linux-gnueabihf')]
        def build(cc,extra,target,files,libs):
            subprocess.run([cc,*flags,*extra,*map(str,files),*libs,'-o',str(target)],check=True,env=env)
        files=[ROOT/'Tools/atlas_file_rpc_process_fixture.c',ROOT/'Software/tools/atlas_file_rpc.c',]
        media=[ROOT/'Tools/test_atlasfs_generation_media.c',ROOT/'Software/tools/atlas_disk_image.c']
        sanitize=['-fsanitize=address,undefined','-fno-omit-frame-pointer','-O1','-no-pie'] if a.sanitize_host else []
        build('cc',[*sanitize,'-I'+str(ROOT/'Software/tools')],d/'host',files,['-lcrypto'])
        build(a.cc,[*arm_flags,'-I'+str(ROOT/'Software/tools')],d/'arm',files,['-lcrypto','-ldl','-lz','-lzstd'])
        build('cc',sanitize,d/'media-host',media,[])
        build(a.cc,arm_flags,d/'media-arm',media,[])
        h=scenario([str(d/'host')],[str(d/'media-host')],d/'host-store')
        q=scenario([a.qemu_arm,'-cpu','cortex-a9',str(d/'arm')],[a.qemu_arm,'-cpu','cortex-a9',str(d/'media-arm')],d/'arm-store')
        assert h==q,(h,q)
        import json
        report={'host':h,'arm_cortex_a9_qemu':q,'exact_response_and_image_match':True,'host_asan_ubsan':a.sanitize_host,'physical_hps':False}
        print(json.dumps(report,indent=2))
        if a.report:a.report.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
