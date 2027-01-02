"""Real guarded catalog -> bounded native dialog pages, no file operations."""
import ctypes as C,os,struct,tempfile
from pathlib import Path
from test_atlas_file_store import build,load,HOOK
from test_atlas_file_mount_store import GUARD
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,Rcp,rcp,CODE
from test_atlas_native_office_intent_client import Notice,BOOT,GEN
from test_atlas_native_office_selection import Source,View,Plan,OBS
P=C.c_void_p
ROWS=4;WORDS=104;SIZE=WORDS*2
def oracle(receipt,n,files,first):
    names=sorted(name for name in files if name.endswith('.ASH' if n.profile==1 else '.ADB'))
    entries=names[first:first+ROWS]
    header=[0x5044,1,n.serial&65535,n.serial>>16,n.owner,n.profile,n.mode,n.bank,n.save,n.key_sequence,len(names),first,len(entries)]
    header+=list(struct.unpack('<4H',struct.pack('<Q',receipt.generation)))
    header+=list(struct.unpack('<16H',bytes(receipt.digest)))
    header += [receipt.sectors&65535,receipt.sectors>>16,0]
    assert len(header)==36
    data=header+sum([list(map(ord,s))+[0]*(17-len(s)) for s in entries],[])+[0]*((ROWS-len(entries))*17)
    assert len(data)==WORDS
    data[35]=(-sum(data))&65535
    return struct.pack('<104H',*data)
def make_page_fixture(notice,files,first=0):
    """Real guarded C store/pager for native ROM co-simulation. The notice
    and placement in native RAM remain explicitly trusted test fixtures."""
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=ROOT/'Software/tools';so=d/'page_fixture.so'
        build(so,flags=(str(src/'atlas_native_office_selection.c'),str(src/'atlas_file_mount_witness.c')))
        l=load(so)
        l.atlas_mount_witness_open.argtypes=[C.c_char_p,C.POINTER(P)];l.atlas_mount_witness_open.restype=C.c_int
        l.atlas_mount_witness_dup_fd.argtypes=[P];l.atlas_mount_witness_dup_fd.restype=C.c_int
        l.atlas_mount_witness_close.argtypes=[P]
        l.atlas_store_open_guarded.argtypes=[C.c_int,C.c_uint,C.POINTER(C.c_uint16),C.c_size_t,C.POINTER(C.c_uint16),C.c_size_t,HOOK,P,GUARD,P,C.POINTER(P)];l.atlas_store_open_guarded.restype=C.c_uint16
        l.atlas_office_selection_create.argtypes=[P,C.POINTER(Source),C.c_uint64,C.c_uint64];l.atlas_office_selection_create.restype=P
        l.atlas_office_selection_begin.argtypes=[P,C.POINTER(Rcp),C.POINTER(View)];l.atlas_office_selection_begin.restype=C.c_uint16
        l.atlas_office_selection_page.argtypes=[P,C.c_uint32,C.c_uint16,P,C.c_size_t];l.atlas_office_selection_page.restype=C.c_uint16
        l.atlas_office_selection_destroy.argtypes=[P]
        root=d/'store';fs=GenerationStore.initialize(root,build_image(files));old=fs.read();receipt=rcp(old.receipt)
        w=P();store=P();assert l.atlas_mount_witness_open(os.fsencode(root),C.byref(w))==0
        fd=l.atlas_mount_witness_dup_fd(w);assert fd>=0
        guard=GUARD(('atlas_mount_witness_guard',l));hook=HOOK()
        try:assert l.atlas_store_open_guarded(fd,3,None,0,None,0,hook,None,guard,w,C.byref(store))==0
        finally:os.close(fd)
        @OBS
        def observe(_,expected,out):
            if expected not in (0,notice.serial):return 0
            out[0]=notice;return 1
        source=Source(None,observe);broker=l.atlas_office_selection_create(store,C.byref(source),notice.boot,notice.generation);assert broker
        try:
            v=View();assert l.atlas_office_selection_begin(broker,C.byref(receipt),C.byref(v))==0
            out=C.create_string_buffer(SIZE);assert l.atlas_office_selection_page(broker,notice.serial,first,out,SIZE)==0
            assert out.raw==oracle(receipt,notice,files,first) and fs.read()==old
            return out.raw
        finally:
            l.atlas_office_selection_destroy(broker);l.atlas_store_close(store);l.atlas_mount_witness_close(w)
def main():
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=ROOT/'Software/tools';so=d/'page.so'
        build(so,flags=(str(src/'atlas_native_office_selection.c'),str(src/'atlas_file_mount_witness.c')))
        l=load(so)
        l.atlas_mount_witness_open.argtypes=[C.c_char_p,C.POINTER(P)];l.atlas_mount_witness_open.restype=C.c_int
        l.atlas_mount_witness_dup_fd.argtypes=[P];l.atlas_mount_witness_dup_fd.restype=C.c_int
        l.atlas_mount_witness_close.argtypes=[P]
        l.atlas_store_open_guarded.argtypes=[C.c_int,C.c_uint,C.POINTER(C.c_uint16),C.c_size_t,C.POINTER(C.c_uint16),C.c_size_t,HOOK,P,GUARD,P,C.POINTER(P)];l.atlas_store_open_guarded.restype=C.c_uint16
        l.atlas_office_selection_create.argtypes=[P,C.POINTER(Source),C.c_uint64,C.c_uint64];l.atlas_office_selection_create.restype=P
        l.atlas_office_selection_begin.argtypes=[P,C.POINTER(Rcp),C.POINTER(View)];l.atlas_office_selection_begin.restype=C.c_uint16
        l.atlas_office_selection_cancel.argtypes=[P,C.c_uint32];l.atlas_office_selection_cancel.restype=C.c_uint16
        l.atlas_office_selection_destroy.argtypes=[P]
        # RED: this explicit read-only pager is not available in the old selection broker.
        assert hasattr(l,'atlas_office_selection_page'),"protected bounded dialog pager is not implemented"
        l.atlas_office_selection_page.argtypes=[P,C.c_uint32,C.c_uint16,P,C.c_size_t];l.atlas_office_selection_page.restype=C.c_uint16
        checks=0;vectors=0
        class Case:
            def __init__(self,tag,files,p=1,save=0):
                self.path=d/tag;self.fs=GenerationStore.initialize(self.path,build_image(files));self.original=self.fs.read()
                self.receipt=rcp(self.original.receipt);self.files=files;self.n=Notice(BOOT,GEN,0x12340001,0x7788,65535,p,2,1,save);self.pending=True;self.fault=False
                self.w=P();self.s=P();assert l.atlas_mount_witness_open(os.fsencode(self.path),C.byref(self.w))==0
                fd=l.atlas_mount_witness_dup_fd(self.w);self.guard=GUARD(('atlas_mount_witness_guard',l));self.hook=HOOK()
                try:assert l.atlas_store_open_guarded(fd,3,None,0,None,0,self.hook,None,self.guard,self.w,C.byref(self.s))==0
                finally:os.close(fd)
                @OBS
                def observe(_,serial,out):
                    if self.fault:return -1
                    if not self.pending or serial not in (0,self.n.serial):return 0
                    out[0]=self.n;return 1
                self.source=Source(None,observe);self.b=l.atlas_office_selection_create(self.s,C.byref(self.source),BOOT,GEN);assert self.b
                v=View();assert l.atlas_office_selection_begin(self.b,C.byref(self.receipt),C.byref(v))==0
            def page(self,first,want='OK',serial=None,size=SIZE):
                nonlocal checks,vectors
                out=C.create_string_buffer(b'\x5a'*SIZE,SIZE)
                r=l.atlas_office_selection_page(self.b,self.n.serial if serial is None else serial,first,out,size)
                assert r==CODE[want],(first,r,want)
                if want=='OK':assert out.raw==oracle(self.receipt,self.n,self.files,first);vectors+=1
                elif size==SIZE:assert out.raw==bytes(SIZE),(want,out.raw.hex())
                else:assert out.raw==b'\x5a'*SIZE
                checks+=1;return out.raw
            def close(self):l.atlas_office_selection_destroy(self.b);l.atlas_store_close(self.s);l.atlas_mount_witness_close(self.w)
        for count in (0,1,3,4,5,9,255,256):
            files={f'F{i:03}.ASH':b'a' for i in range(count)}
            c=Case(f'n{count}',files)
            try:
                for first in range(0,max(count,1),ROWS):c.page(first)
                c.page(1,'BAD_OFFSET');c.page(((max(1,count)+3)//4)*4,'BAD_OFFSET');c.page(0,'STALE_GRANT',serial=c.n.serial+1)
                c.page(0,'BAD_LENGTH',size=SIZE-1);c.page(0)
                assert c.fs.read()==c.original
            finally:c.close()
        mixed={'A.ADB':b'd','B.ASH':b's','Z-DB_22.ADB':b'other','README.TXT':b'ignore','A.TXT':b'none'}
        for profile in (1,2,3):
            c=Case(f'mixed{profile}',mixed,p=profile,save=1)
            try:
                c.page(0);c.pending=False;c.page(0,'STALE_GRANT');c.pending=True;c.page(0,'STALE_GRANT')
                assert c.fs.read()==c.original
            finally:c.close()
        c=Case('stale',mixed)
        try:
            c.page(0);c.fs.update(c.original.receipt,{'C.ASH':b'new'});c.page(0,'STALE_GENERATION');c.page(0,'STALE_GRANT')
        finally:c.close()
        c=Case('cancel',mixed)
        try:
            c.page(0);assert l.atlas_office_selection_cancel(c.b,c.n.serial)==0;c.page(0,'STALE_GRANT')
        finally:c.close()
        c=Case('mount',mixed)
        try:
            c.page(0);c.path.rename(d/'detached');c.path.mkdir();c.page(0,'ACCESS');c.page(0,'STALE_GRANT')
        finally:c.close()
        c=Case('fault',mixed)
        try:c.fault=True;c.page(0,'STALE_GRANT');c.fault=False;c.page(0,'STALE_GRANT')
        finally:c.close()
        print('PASS',checks,'bounded dialog page checks;',vectors,'exact independent packed little-endian page vectors')
if __name__=='__main__':main()
