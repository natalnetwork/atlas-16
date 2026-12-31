"""Actual RTL captured word strobes -> compiled C file RPC -> real generation store."""
import argparse,hashlib,json,os,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,parse_image,FaultIO,BOOT,LEASE,BEGIN,CHUNK,STATUS,COMMIT,RELEASE,CODE,decode,md
from test_atlas_file_rpc_arm import Fixture
FIELDS='state armed fenced req id boot lease owner crej hrej cvalid cdata hvalid hdata cwords hwords armready'.split()
IDLE,FILL,QUEUED,CLAIMED,RESPONSE,READY,FENCED=range(7)
class RTL:
    def __init__(self,cmd):
        self.p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,text=True)
        self.count=0
    def op(self,op,a=0,b=0,c=0):
        self.p.stdin.write(f'{op:x} {a:x} {b:x} {c:x}\n');self.p.stdin.flush()
        line=self.p.stdout.readline();assert line.startswith('R '),(line,self.p.stderr.read())
        try:r=dict(zip(FIELDS,[int(x,16) for x in line.split()[1:]]))
        except ValueError as e:raise AssertionError('unknown RTL output '+line) from e
        assert len(r)==len(FIELDS),line;self.count+=1
        assert not(r['cvalid'] and r['hvalid']),r
        if not r['cvalid']:assert r['cdata']==0,r
        if not r['hvalid']:assert r['hdata']==0,r
        return r
    def arm(self,boot,lease,owner=1,recovered=True):
        return self.op(0,boot,lease,owner|(int(recovered)<<16))
    def tag(self,r,wrong=0):return self.op(4,r['boot'],r['lease']+wrong,r['id'])
    def fill(self,packet):
        assert len(packet)==564
        assert self.op(1,1)['state']==FILL
        for i,w in enumerate(struct.unpack('<282H',packet)):
            r=self.op(2,w);assert r['state']==FILL and r['cwords']==i+1 and not r['crej'],r
        q=self.op(2,0xffff);assert q['crej'] and q['cwords']==282
        r=self.op(1,2);assert r['state']==QUEUED and r['req']
        return r
    def capture(self,r):
        self.tag(r);r=self.op(5,1);assert r['state']==CLAIMED
        q=self.op(5,2);assert q['state']==CLAIMED and q['hrej']
        assert self.op(7,0)['hrej']
        got=bytearray()
        for i in range(282):
            q=self.op(6);assert q['hvalid'] and q['hwords']==i+1 and not q['hrej'],q
            got.extend(struct.pack('<H',q['hdata']))
        return bytes(got)
    def publish(self,response):
        assert len(response)==124
        r=self.op(5,2);assert r['state']==RESPONSE
        for i,w in enumerate(struct.unpack('<62H',response)):
            r=self.op(7,w);assert r['state']==RESPONSE and r['hwords']==i+1 and not r['hrej'],r
        r=self.op(5,3);assert r['state']==READY
        got=bytearray()
        for i in range(62):
            q=self.op(3);assert q['cvalid'] and q['cwords']==i+1 and not q['crej'],q
            got.extend(struct.pack('<H',q['cdata']))
        assert self.op(1,3)['state']==IDLE
        return bytes(got)
    def close(self):
        self.p.stdin.close();out=self.p.stdout.read();err=self.p.stderr.read();self.p.wait(20)
        assert self.p.returncode==0,(out,err)
def scenario(vvp,exe,host,root):
    root.mkdir();io=FaultIO();store=GenerationStore.initialize(root/'store',build_image({'A.TXT':b'original'}),io=io);old=store.read()
    f=Fixture(host,store);assert f.bind()[0]==0
    a=RTL([*vvp,str(exe)]);trace=hashlib.sha256();wire=0;ids=[]
    try:
        # No authority from guest, incomplete frame cannot be submitted.
        assert a.op(1,1)['crej'];assert not a.arm(BOOT,LEASE,recovered=False)['armed']
        assert a.arm(BOOT,LEASE)['armed'];assert a.op(1,1)['state']==FILL
        assert a.op(2,0xdead)['cwords']==1
        r=a.op(1,2);assert r['state']==FILL and r['crej'] and not r['req']
        assert a.op(1,4)['state']==IDLE
        # Simultaneous guest cancel beats host claim; no backend involved.
        p=f.wire(BEGIN,name=b'NO.TXT',offset=0,payload=md(b''))
        r=a.fill(p);a.tag(r);r=a.op(11);assert r['state']==IDLE and not r['req'] and r['hrej']
        def transport(packet,expected='OK'):
            nonlocal wire
            r=a.fill(packet);ids.append(r['id'])
            # Host tag must match, even if numerically equal wire owner.
            a.tag(r,1);x=a.op(5,1);assert x['state']==QUEUED and x['hrej']
            x=a.op(6);assert not x['hvalid'] and x['hrej']
            # Guest may neither read nor modify queued frame.
            assert a.op(2,0xffff)['crej'];assert a.op(3)['crej']
            captured=a.capture(r);assert captured==packet
            assert a.op(6)['hrej'];assert a.op(2,1)['crej']
            # Attempt partial reply publish before all words is illegal.
            response=f.raw(captured,ingress=f.ingress(boot=r['boot'],lease=r['lease'],owner=r['owner']))
            result=a.op(5,2);assert result['state']==RESPONSE
            assert a.op(7,struct.unpack_from('<H',response)[0])['hwords']==1
            q=a.op(5,3);assert q['state']==RESPONSE and q['hrej']
            assert a.op(3)['crej']
            for i,w in enumerate(struct.unpack('<62H',response)[1:],1):
                q=a.op(7,w);assert q['hwords']==i+1 and not q['hrej']
            assert a.op(7,0)['hrej'];assert a.op(5,3)['state']==READY
            assert a.op(1,3)['crej'] # early ACK forbidden
            got=bytearray()
            for i in range(62):
                x=a.op(3);assert x['cvalid'] and x['cwords']==i+1;got.extend(struct.pack('<H',x['cdata']))
            assert a.op(3)['crej'];assert bytes(got)==response
            assert a.op(1,3)['state']==IDLE
            trace.update(response);wire+=1;rr=decode(response);assert rr['code']==expected,rr
            return rr
        data=bytes(range(256))*4+b'xyz';rr=transport(f.wire(BEGIN,name=b'B.TXT',offset=len(data),payload=md(data)));t=rr['txid']
        for i in range(0,len(data),512):
            packet=f.wire(CHUNK,txid=t,offset=i,payload=data[i:i+512]);rr=transport(packet);assert rr['got']==min(i+512,len(data))
            if i==0:assert transport(packet)==rr
        r=transport(f.wire(COMMIT,txid=t));assert r['outcome']=='COMMITTED'
        assert transport(f.wire(COMMIT,txid=t))==r and f.saves==1
        transport(f.wire(RELEASE,txid=t))
        assert store.read_retained(old.receipt)==old
        # A fresh lease after old transport revocation (explicit adapter).
        assert a.op(8)['state']==IDLE;f.lease=LEASE+1;assert f.bind()[0]==0
        assert a.arm(BOOT,LEASE+1)['armed']
        # Actual persistent UNKNOWN crosses the complete RTL response;
        # duplicate commit is a terminal observation, no backend replay.
        t=transport(f.wire(BEGIN,name=b'U.TXT',offset=1,payload=md(b'u')))['txid']
        transport(f.wire(CHUNK,txid=t,payload=b'u'));io.fault='pointer-replaced'
        pending=transport(f.wire(COMMIT,txid=t),expected='IO')
        assert pending['outcome']=='UNKNOWN' and f.saves==2
        assert transport(f.wire(COMMIT,txid=t),expected='IO')==pending and f.saves==2
        transport(f.wire(RELEASE,txid=t),expected='UNCERTAIN')
        io.fault=None;observed=f.reconcile();trace.update(observed)
        assert decode(observed)['outcome']=='PROPOSED_VISIBLE'
        transport(f.wire(RELEASE,txid=t));assert a.op(8)['state']==IDLE
        f.lease+=1;assert f.bind()[0]==0;assert a.arm(BOOT,f.lease)['armed']
        t=transport(f.wire(BEGIN,name=b'C.TXT',offset=1,payload=md(b'x')))['txid']
        transport(f.wire(CHUNK,txid=t,payload=b'x'))
        packet=f.wire(COMMIT,txid=t);r=a.fill(packet);ids.append(r['id']);captured=a.capture(r);assert captured==packet
        response=f.raw(captured);trace.update(response);assert decode(response)['outcome']=='COMMITTED' and f.saves==3
        # Lost result AFTER C commit: CPU cancel fences channel, no replay.
        q=a.op(1,4);assert q['state']==FENCED and q['fenced'] and not q['armed']
        assert a.op(5,2)['hrej'];assert a.op(7,0)['hrej'];assert a.op(3)['crej']
        assert not a.arm(BOOT,f.lease)['armed'];assert not a.arm(BOOT,f.lease+1,recovered=False)['armed']
        assert f.revoke()==CODE['OK'];f.lease+=1;assert f.bind()[0]==0;assert a.arm(BOOT,f.lease)['armed']
        # Actual new pinned file is correct; old tagged reply forbidden.
        packet=f.wire(BEGIN,name=b'D.TXT',offset=0,payload=md(b''));r=a.fill(packet);ids.append(r['id'])
        a.op(4,BOOT,f.lease-1,r['id']-1);assert a.op(5,1)['hrej']
        assert a.capture(r)==packet
        result=f.raw(packet);trace.update(result);assert decode(result)['code']=='OK'
        # Revoke simultaneous with full response publication wins.
        assert a.op(5,2)['state']==RESPONSE
        for w in struct.unpack('<62H',result):assert not a.op(7,w)['hrej']
        x=a.op(13);assert x['state']==FENCED and x['hrej'] and not x['armed']
        assert a.op(3)['crej'];assert f.revoke()==0
        f.lease+=1;assert f.bind()[0]==0;assert a.arm(BOOT,f.lease)['armed']
        p=f.wire(BEGIN,name=b'E.TXT',offset=0,payload=md(b''))
        z=a.fill(p);ids.append(z['id']);assert a.capture(z)==p
        # Reset during claim blocks until fresh external recovery.
        assert a.op(9)['state']==IDLE;assert not a.arm(BOOT,f.lease,recovered=False)['armed']
        a.tag(z);assert a.op(5,1)['hrej'];assert f.revoke()==0
        assert a.arm(BOOT+1,f.lease+1,recovered=True)['armed']
        assert store.read_retained(old.receipt)==old
        contents={e.name:e.data for e in parse_image(store.read().image).entries}
        assert contents=={'A.TXT':b'original','B.TXT':data,'C.TXT':b'x','U.TXT':b'u'},contents.keys()
        assert len(set(ids))==len(ids)
        return dict(rtl_strobes=a.count,wire_frames_published=wire,wire_host_frames=wire+2,trusted_reconciliations=1,wire_sha256=trace.hexdigest(),
                    final_image_sha256=store.read().receipt.sha256,backend_save_calls=f.saves,
                    backend_inspect_calls=f.inspects,transport_ids=ids)
    finally:
        a.close();f.finish()
def main():
    p=argparse.ArgumentParser();p.add_argument('--iverilog',required=True);p.add_argument('--vvp',required=True);p.add_argument('--ivl',required=True);p.add_argument('--cc',default='cc');p.add_argument('--qemu-arm');p.add_argument('--sysroot',type=Path);p.add_argument('--report',type=Path);args=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);exe=d/'rtl.vvp';host=d/'fixture'
        subprocess.run([args.iverilog,'-B',args.ivl,'-g2012','-s','tb_atlas_file_transport_cosim','-o',str(exe),os.environ.get('ATLAS_TRANSPORT_SOURCE',str(ROOT/'Hardware/atlas_file_transport.sv')),str(ROOT/'Hardware/tb_atlas_file_transport_cosim.sv')],check=True)
        flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-pthread','-I'+str(ROOT/'Software/tools')]
        env=dict(os.environ);extra=[];libs=['-lcrypto'];cmd=[str(host)]
        if args.qemu_arm:
            assert args.sysroot;root=args.sysroot.resolve();extra=['-mcpu=cortex-a9','-mfpu=vfpv3-d16','-mfloat-abi=hard','-static','-I'+str(root/'usr/include'),'-I'+str(root/'usr/include/arm-linux-gnueabihf'),'-L'+str(root/'usr/lib/arm-linux-gnueabihf')];libs+=['-ldl','-lz','-lzstd']
            env['LD_LIBRARY_PATH']=str(root/'usr/lib/x86_64-linux-gnu')+':'+env.get('LD_LIBRARY_PATH','')
            cmd=[args.qemu_arm,'-cpu','cortex-a9',str(host)]
        subprocess.run([args.cc,*flags,*extra,str(ROOT/'Tools/atlas_file_rpc_process_fixture.c'),str(ROOT/'Software/tools/atlas_file_rpc.c'),*libs,'-o',str(host)],env=env,check=True)
        r=scenario([args.vvp,'-M',args.ivl],exe,cmd,d/'scenario')
        print(json.dumps(r,indent=2))
        if args.report:args.report.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':main()
