"""Guarded immutable AtlasFS catalog + one-shot Office selection proposal."""
import ctypes as C,os,tempfile
from pathlib import Path
from test_atlas_file_store import build,load,Store,HOOK
from test_atlas_file_mount_store import GUARD
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,Rcp,Catalog,rcp,pyr,CODE
from test_atlas_native_office_intent_client import Notice,BOOT,GEN
P=C.c_void_p;NAMES=(C.c_char*17)*256
OBS=C.CFUNCTYPE(C.c_int,P,C.c_uint32,C.POINTER(Notice))
class Source(C.Structure):_fields_=[('context',P),('observe',OBS)]
class View(C.Structure):_fields_=[('notice',Notice),('receipt',Rcp),('count',C.c_uint16),('names',NAMES)]
class Plan(C.Structure):_fields_=[('notice',Notice),('receipt',Rcp),('name',C.c_char*17),('replace',C.c_uint8)]
def main():
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);so=d/'selection.so';src=ROOT/'Software/tools'
        build(so,flags=tuple(str(src/x) for x in ('atlas_native_office_selection.c','atlas_file_mount_witness.c')))
        l=load(so)
        l.atlas_mount_witness_open.argtypes=[C.c_char_p,C.POINTER(P)];l.atlas_mount_witness_open.restype=C.c_int
        l.atlas_mount_witness_dup_fd.argtypes=[P];l.atlas_mount_witness_dup_fd.restype=C.c_int
        l.atlas_mount_witness_close.argtypes=[P];l.atlas_mount_witness_close.restype=None
        l.atlas_store_open_guarded.argtypes=[C.c_int,C.c_uint,C.POINTER(C.c_uint16),C.c_size_t,C.POINTER(C.c_uint16),C.c_size_t,HOOK,P,GUARD,P,C.POINTER(P)];l.atlas_store_open_guarded.restype=C.c_uint16
        l.atlas_store_catalog.argtypes=[P,C.POINTER(Rcp),C.POINTER(Catalog)];l.atlas_store_catalog.restype=C.c_uint16
        l.atlas_office_selection_create.argtypes=[P,C.POINTER(Source),C.c_uint64,C.c_uint64];l.atlas_office_selection_create.restype=P
        l.atlas_office_selection_begin.argtypes=[P,C.POINTER(Rcp),C.POINTER(View)];l.atlas_office_selection_begin.restype=C.c_uint16
        l.atlas_office_selection_choose.argtypes=[P,C.c_uint32,C.c_char_p,C.c_int,C.POINTER(Plan)];l.atlas_office_selection_choose.restype=C.c_uint16
        l.atlas_office_selection_cancel.argtypes=[P,C.c_uint32];l.atlas_office_selection_cancel.restype=C.c_uint16
        l.atlas_office_selection_destroy.argtypes=[P];checks=0
        def check(got,expected):
            nonlocal checks
            assert got==CODE[expected],(got,expected);checks+=1
        class Case:
            def __init__(self,tag,files,ung=False,blocked=()):
                self.root=d/tag;self.store=GenerationStore.initialize(self.root,build_image(files));self.old=self.store.read();self.receipt=rcp(self.old.receipt)
                self.witness=P();self.s=P();self.serial=1;self.save=0;self.profile=1;self.pending=True;self.owner=77;self.calls=0;self.fault=None
                self.cb=HOOK();self.guard=GUARD(('atlas_mount_witness_guard',l));self.ung=ung
                if ung:
                    self.raw=Store(l,self.root);self.s=self.raw.s
                else:
                    assert l.atlas_mount_witness_open(os.fsencode(self.root),C.byref(self.witness))==0
                    fd=l.atlas_mount_witness_dup_fd(self.witness);assert fd>=0
                    br=(C.c_uint16*len(blocked))(*blocked)
                    try:assert l.atlas_store_open_guarded(fd,3,br,len(br),None,0,self.cb,None,self.guard,self.witness,C.byref(self.s))==0
                    finally:os.close(fd)
                @OBS
                def observe(_,expected,out):
                    self.calls+=1
                    if self.fault=='ambiguous':return -1
                    if not self.pending or (expected and expected!=self.serial):return 0
                    n=out.contents;n.boot=BOOT;n.generation=GEN+(self.fault=='wrong-gen');n.owner=self.owner;n.profile=self.profile;n.mode=2;n.bank=1;n.serial=self.serial;n.save=self.save;n.key_sequence=self.serial&65535
                    if self.fault=='change-on-second' and self.calls%2==0:n.owner+=1
                    return 1
                self.source=Source(None,observe);self.b=l.atlas_office_selection_create(self.s,C.byref(self.source),BOOT,GEN);assert self.b
            def begin(self,want,names=()):
                v=View();C.memset(C.byref(v),0xa5,C.sizeof(v));check(l.atlas_office_selection_begin(self.b,C.byref(self.receipt),C.byref(v)),want)
                if want=='OK':
                    assert v.notice.serial==self.serial and pyr(v.receipt)==pyr(self.receipt)
                    assert tuple(bytes(v.names[i]).split(b'\0')[0].decode()for i in range(v.count))==tuple(names)
                else:assert bytes(v)==bytes(C.sizeof(v))
            def choose(self,name,want,replace=0,serial=None):
                p=Plan();C.memset(C.byref(p),0xa5,C.sizeof(p));check(l.atlas_office_selection_choose(self.b,self.serial if serial is None else serial,name.encode(),replace,C.byref(p)),want)
                if want=='OK':assert p.notice.serial==self.serial and p.name==name.encode() and p.replace==replace and pyr(p.receipt)==pyr(self.receipt)
                else:assert bytes(p)==bytes(C.sizeof(p))
            def cancel(self,want,serial=None):check(l.atlas_office_selection_cancel(self.b,self.serial if serial is None else serial),want)
            def close(self):
                l.atlas_office_selection_destroy(self.b)
                if self.ung:self.raw.close()
                else:l.atlas_store_close(self.s);l.atlas_mount_witness_close(self.witness)
        files={'A.ASH':b'asheet','B.ASH':b'another','A.ADB':b'database','README.TXT':b'ignored','ZZ.ATX':b'ignored'}
        c=Case('main',files)
        try:
            c.begin('OK',('A.ASH','B.ASH'));c.begin('BUSY');c.choose('A.ASH','STALE_GRANT',serial=2);c.choose('a.ash','BAD_NAME')
            c.choose('../A.ASH','BAD_NAME');c.choose('A.ADB','BAD_NAME');c.choose('NONEXIST.ASH','ACCESS');c.choose('A.ASH','BAD_REPLACE',1)
            c.choose('B.ASH','OK');c.choose('B.ASH','STALE_GRANT');c.begin('STALE_GRANT')
            c.serial+=1;c.save=1;c.begin('OK',('A.ASH','B.ASH'));c.choose('A.ASH','EXISTS');c.choose('NEW.ASH','BAD_REPLACE',1);c.choose('A.ASH','OK',1)
            c.serial+=1;c.begin('OK',('A.ASH','B.ASH'));c.choose('NEW.ASH','OK')
            c.serial+=1;c.profile=2;c.save=0;c.begin('OK',('A.ADB',));c.cancel('STALE_GRANT',999);c.cancel('OK');c.begin('STALE_GRANT')
            c.serial+=1;c.profile=3;c.begin('OK',('A.ADB',));c.pending=False;c.choose('A.ADB','STALE_GRANT');c.pending=True;c.begin('STALE_GRANT')
            c.serial+=1;c.begin('OK',('A.ADB',));c.owner+=1;c.choose('A.ADB','STALE_GRANT');c.owner-=1;c.serial+=1;c.begin('STALE_GRANT')
            assert c.store.read()==c.old
        finally:c.close()
        for tag in ('ambiguous','wrong-gen','change-on-second','unguarded','blocked','changed-current','lost-mount'):
            c=Case(tag,files,ung=tag=='unguarded',blocked=(0,) if tag=='blocked' else ())
            try:
                if tag in ('ambiguous','wrong-gen','change-on-second'):c.fault=tag;c.begin('STALE_GRANT')
                elif tag=='unguarded':c.begin('ACCESS')
                elif tag=='blocked':c.begin('BLOCKED_READ')
                else:
                    c.begin('OK',('A.ASH','B.ASH'))
                    if tag=='changed-current':
                        c.store.update(c.old.receipt,{'C.ASH':b'C'})
                        c.choose('A.ASH','STALE_GENERATION')
                    else:
                        detached=d/'detached';c.root.rename(detached);c.root.mkdir();(c.root/'sentinel').write_bytes(b'keep')
                        c.choose('A.ASH','ACCESS');assert (c.root/'sentinel').read_bytes()==b'keep'
                if tag not in ('changed-current','lost-mount'):assert c.store.read()==c.old
            finally:c.close()
        c=Case('full',{f'F{i:03}.ASH':b'x' for i in range(256)})
        try:c.begin('OK',tuple(f'F{i:03}.ASH'for i in range(256)));c.choose('F255.ASH','OK');assert c.store.read()==c.old
        finally:c.close()
        c=Case('empty',{})
        try:c.begin('OK');c.choose('MISSING.ASH','ACCESS');c.cancel('OK');c.serial+=1;c.save=1;c.begin('OK');c.choose('FIRST.ASH','OK');assert c.store.read()==c.old
        finally:c.close()
        print('PASS',checks,'guarded immutable catalog and one-shot choice checks; 256-entry bound, stale mount/generation, no storage mutation')
if __name__=='__main__':main()
