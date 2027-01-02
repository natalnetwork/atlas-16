"""Real full ROM keyboard -> retired intent -> AOI1 RTL/window -> C client."""
import ctypes as C,subprocess
from test_atlas_native_office_intent_client import ROOT,ROM,P,READ,WRITE,OBS,Context,Notice,Io
def exercise(cmd,d,profile):
    so=d/'intent.so';src=ROOT/'Software/tools'
    subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-shared','-fPIC',str(src/'atlas_native_office_intent_client.c'),'-o',str(so)],check=True)
    l=C.CDLL(str(so));l.atlas_office_intent_client_create.argtypes=[C.POINTER(Io),C.c_uint];l.atlas_office_intent_client_create.restype=P
    l.atlas_office_intent_client_query.argtypes=[P,C.c_uint32,C.POINTER(Notice)];l.atlas_office_intent_client_query.restype=C.c_int
    l.atlas_office_intent_client_destroy.argtypes=[P]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=0)
    line=proc.stdout.readline();assert line.startswith('READY '),(line,proc.stderr.read())
    owner,pr,mode,bank=(int(x,16)for x in line.split()[1:]);assert pr==profile
    writes=[]
    def op(code,a=0,b=0,c=0,d=0):
        proc.stdin.write(f'{code:x} {a:x} {b:x} {c:x} {d:x}\n');proc.stdin.flush()
        line=proc.stdout.readline();assert line.startswith('R '),(line,proc.stderr.read())
        return int(line.split()[1],16)
    @READ
    def read(_,i,out):out[0]=op(0,i);return 0
    @WRITE
    def write(_,i,v):writes.append((i,v));op(1,i,v);return 0
    @OBS
    def observe(_,rom,out):
        assert bytes(rom[:32]).hex()==ROM
        flags=op(9);x=out.contents
        x.boot=77;x.generation=88;x.owner=owner;x.profile=pr;x.mode=mode;x.bank=bank;x.live=1
        x.host_drained=flags&1;x.cpu_drained=(flags>>1)&1;x.host_fresh=(flags>>2)&1;x.cpu_fresh=(flags>>3)&1
        return 0
    io=Io(None,read,write,observe);client=l.atlas_office_intent_client_create(C.byref(io),256);assert client
    def query(want,expected=0,serial=None,save=None,seq=None):
        n=Notice();r=l.atlas_office_intent_client_query(client,expected,C.byref(n))
        assert r==want,(profile,r,want,writes)
        if want==1:
            assert (n.boot,n.generation,n.owner,n.profile,n.mode,n.bank,n.serial,n.save)==(77,88,owner,pr,mode,bank,serial,save)
            if seq is not None:assert n.key_sequence==seq
        else:assert bytes(n)==bytes(C.sizeof(n))
    try:
        query(1,serial=1,save=0);seq=op(10,146);query(1,1,1,0,seq) # held key
        op(10,0);seq=op(10,147);query(0,1);query(1,2,2,1,seq)
        op(10,148);query(0,2);op(10,0);seq=op(10,146);query(1,3,3,0,seq)
        assert [v for i,v in writes if i==2]==[v for i,v in writes if i==12]==list(range(1,7))
    finally:l.atlas_office_intent_client_destroy(client);proc.stdin.close()
    out=proc.stdout.read();err=proc.stderr.read();proc.wait(20);assert proc.returncode==0 and 'PASS actual Office ROM keyboard' in out,(out,err)
    print(out.strip(),flush=True)
