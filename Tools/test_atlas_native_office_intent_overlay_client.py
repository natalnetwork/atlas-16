"""Real full ROM keyboard -> retired intent -> AOI1 RTL/window -> C client."""
import ctypes as C,subprocess,os
from test_atlas_native_office_intent_client import ROOT,ROM,P,READ,WRITE,OBS,Context,Notice,Io
from test_atlas_native_office_selection import Source,View,Plan,OBS as SELECT,GUARD,HOOK,Rcp,rcp,CODE,GenerationStore,build_image
def exercise(cmd,d,profile):
    so=d/'intent.so';src=ROOT/'Software/tools'
    subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-shared','-fPIC',str(src/'atlas_native_office_intent_client.c'),str(src/'atlas_native_office_selection.c'),str(src/'atlas_file_store.c'),str(src/'atlas_file_mount_witness.c'),'-lcrypto','-o',str(so)],check=True)
    l=C.CDLL(str(so));l.atlas_office_intent_client_create.argtypes=[C.POINTER(Io),C.c_uint];l.atlas_office_intent_client_create.restype=P
    l.atlas_office_intent_client_query.argtypes=[P,C.c_uint32,C.POINTER(Notice)];l.atlas_office_intent_client_query.restype=C.c_int
    l.atlas_office_intent_client_destroy.argtypes=[P]
    l.atlas_mount_witness_open.argtypes=[C.c_char_p,C.POINTER(P)];l.atlas_mount_witness_open.restype=C.c_int
    l.atlas_mount_witness_dup_fd.argtypes=[P];l.atlas_mount_witness_dup_fd.restype=C.c_int
    l.atlas_mount_witness_close.argtypes=[P]
    l.atlas_store_open_guarded.argtypes=[C.c_int,C.c_uint,C.POINTER(C.c_uint16),C.c_size_t,C.POINTER(C.c_uint16),C.c_size_t,HOOK,P,GUARD,P,C.POINTER(P)];l.atlas_store_open_guarded.restype=C.c_uint16
    l.atlas_store_close.argtypes=[P]
    l.atlas_office_selection_create.argtypes=[P,C.POINTER(Source),C.c_uint64,C.c_uint64];l.atlas_office_selection_create.restype=P
    l.atlas_office_selection_begin.argtypes=[P,C.POINTER(Rcp),C.POINTER(View)];l.atlas_office_selection_begin.restype=C.c_uint16
    l.atlas_office_selection_choose.argtypes=[P,C.c_uint32,C.c_char_p,C.c_int,C.POINTER(Plan)];l.atlas_office_selection_choose.restype=C.c_uint16
    l.atlas_office_selection_cancel.argtypes=[P,C.c_uint32];l.atlas_office_selection_cancel.restype=C.c_uint16
    l.atlas_office_selection_destroy.argtypes=[P]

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
    # Real read-only C guarded AtlasFS catalog on a disposable image.
    root=d/'store';fs=GenerationStore.initialize(root,build_image({'A.ASH':b'sheet','A.ADB':b'database','README.TXT':b'ignore'}))
    original=fs.read();receipt=rcp(original.receipt);mount=P();store=P()
    assert l.atlas_mount_witness_open(os.fsencode(root),C.byref(mount))==0
    fd=l.atlas_mount_witness_dup_fd(mount);assert fd>=0
    guard=GUARD(('atlas_mount_witness_guard',l));hook=HOOK()
    try:assert l.atlas_store_open_guarded(fd,3,None,0,None,0,hook,None,guard,mount,C.byref(store))==0
    finally:os.close(fd)
    @SELECT
    def source(_,serial,out):return l.atlas_office_intent_client_query(client,serial,out)
    source_io=Source(None,source);broker=l.atlas_office_selection_create(store,C.byref(source_io),77,88);assert broker
    name=b'A.ASH' if profile==1 else b'A.ADB';new=b'B.ASH' if profile==1 else b'B.ADB'
    def choose(serial,filename,replace,want='OK'):
        p=Plan();assert l.atlas_office_selection_choose(broker,serial,filename,replace,C.byref(p))==CODE[want]
        if want=='OK':assert p.notice.serial==serial and p.name==filename and p.replace==replace
        else:assert bytes(p)==bytes(C.sizeof(p))
    def view(serial,want='OK'):
        v=View();assert l.atlas_office_selection_begin(broker,C.byref(receipt),C.byref(v))==CODE[want]
        if want=='OK':assert v.notice.serial==serial and v.count==1 and bytes(v.names[0]).split(b'\0')[0]==name
    try:
        view(1);choose(1,name,0);choose(1,name,0,'STALE_GRANT')
        query(1,serial=1,save=0);seq=op(10,146);query(1,1,1,0,seq) # held key
        op(10,0);seq=op(10,147);query(0,1);query(1,2,2,1,seq);view(2);choose(2,name,0,'EXISTS');choose(2,new,0)
        op(10,148);query(0,2);op(10,0);seq=op(10,146);query(1,3,3,0,seq)
        view(3);op(10,148);choose(3,name,0,'STALE_GRANT')
        assert fs.read()==original
        go=[v for i,v in writes if i==2];assert go==[v for i,v in writes if i==12]==list(range(1,len(go)+1))
    finally:
        l.atlas_office_selection_destroy(broker);l.atlas_store_close(store);l.atlas_mount_witness_close(mount)
        l.atlas_office_intent_client_destroy(client);proc.stdin.close()
    out=proc.stdout.read();err=proc.stderr.read();proc.wait(20);assert proc.returncode==0 and 'PASS actual Office ROM keyboard' in out,(out,err)
    print(out.strip(),flush=True);print("PASS real keyboard to guarded file-choice plans, explicit overwrite refusal and stale event; immutable disk",flush=True)
