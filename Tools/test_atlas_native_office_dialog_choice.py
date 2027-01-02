"""Actual guarded catalog + one-shot independently observed row proposal."""
import ctypes as C,os,tempfile,argparse,hashlib,json
from pathlib import Path
from test_atlas_file_store import build,load,HOOK
from test_atlas_file_mount_store import GUARD
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,Rcp,rcp,CODE,pyr
from test_atlas_native_office_selection import Notice,Source,View,Plan,OBS
P=C.c_void_p
class Result(C.Structure):
    _fields_=[('serial',C.c_uint32),('ticket',C.c_uint32),('owner',C.c_uint16),('index',C.c_uint16)]+[(k,C.c_uint8)for k in ('profile','mode','bank','save','canceled')]
CHOICE=C.CFUNCTYPE(C.c_int,P,C.c_uint32,C.c_uint32,C.POINTER(Result))
class ChoiceSource(C.Structure):_fields_=[('context',P),('observe',CHOICE)]
BOOT=77;GEN=88;TICKET=0x12345678
def main():
 p=argparse.ArgumentParser();p.add_argument('--trace-result',action='append',default=[]);p.add_argument('--hot-trace-result',action='append',default=[]);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
    d=Path(td);src=ROOT/'Software/tools';so=d/'choice.so'
    source=src/'atlas_native_office_dialog_choice.c'
    assert source.is_file(),'choice-to-catalog binder is not implemented'
    build(so,flags=tuple(str(src/x)for x in ('atlas_native_office_selection.c',source.name,'atlas_file_mount_witness.c')))
    l=load(so)
    l.atlas_mount_witness_open.argtypes=[C.c_char_p,C.POINTER(P)];l.atlas_mount_witness_open.restype=C.c_int
    l.atlas_mount_witness_dup_fd.argtypes=[P];l.atlas_mount_witness_dup_fd.restype=C.c_int
    l.atlas_mount_witness_close.argtypes=[P]
    l.atlas_store_open_guarded.argtypes=[C.c_int,C.c_uint,C.POINTER(C.c_uint16),C.c_size_t,C.POINTER(C.c_uint16),C.c_size_t,HOOK,P,GUARD,P,C.POINTER(P)];l.atlas_store_open_guarded.restype=C.c_uint16
    l.atlas_office_selection_create.argtypes=[P,C.POINTER(Source),C.c_uint64,C.c_uint64];l.atlas_office_selection_create.restype=P
    l.atlas_office_selection_begin.argtypes=[P,C.POINTER(Rcp),C.POINTER(View)];l.atlas_office_selection_begin.restype=C.c_uint16
    l.atlas_office_selection_destroy.argtypes=[P]
    l.atlas_office_dialog_choice_create.argtypes=[P,C.POINTER(ChoiceSource)];l.atlas_office_dialog_choice_create.restype=P
    l.atlas_office_dialog_choice_issue.argtypes=[P,C.c_uint32,C.c_uint32,C.c_uint16,P,C.c_size_t];l.atlas_office_dialog_choice_issue.restype=C.c_uint16
    l.atlas_office_dialog_choice_resolve.argtypes=[P,C.c_uint32,C.c_uint32,C.POINTER(Plan)];l.atlas_office_dialog_choice_resolve.restype=C.c_uint16
    l.atlas_office_dialog_choice_destroy.argtypes=[P]
    checks=0
    class Case:
        def __init__(self,tag,profile=1,save=0,serial=7,owner=8,bank=1,empty=False,extra=False,keyseq=9,ticket=TICKET,hot=False):
            self.n=Notice(BOOT,GEN,serial,owner,keyseq,profile,2,bank,save);self.r=Result(serial,ticket,owner,1,profile,2,bank,save,0)
            self.ext='.ASH' if profile==1 else '.ADB'
            self.files={} if empty else {name+self.ext:b'a'for name in (tuple(f'F{i}'for i in range(8)) if extra else ('A','B','C','D') if hot else ('A','B_2','C-3','Z'))}
            self.root=d/tag;self.fs=GenerationStore.initialize(self.root,build_image(self.files));self.old=self.fs.read()
            self.receipt=rcp(self.old.receipt);self.pending=True;self.choice_pending=True;self.fault=None;self.count=0
            self.w=P();self.s=P();assert l.atlas_mount_witness_open(os.fsencode(self.root),C.byref(self.w))==0
            fd=l.atlas_mount_witness_dup_fd(self.w);self.guard=GUARD(('atlas_mount_witness_guard',l));self.hook=HOOK()
            try:assert l.atlas_store_open_guarded(fd,3,None,0,None,0,self.hook,None,self.guard,self.w,C.byref(self.s))==0
            finally:os.close(fd)
            @OBS
            def notice(_,serial,out):
                if not self.pending or serial not in (0,self.n.serial):return 0
                out[0]=self.n;return 1
            @CHOICE
            def choice(_,serial,ticket,out):
                self.count+=1
                if self.fault=='ambiguous':return -1
                if not self.choice_pending:return 0
                out[0]=self.r
                if self.fault=='torn' and self.count%2==0:out.contents.index^=1
                return 1
            self.nsource=Source(None,notice);self.csource=ChoiceSource(None,choice)
            self.b=l.atlas_office_selection_create(self.s,C.byref(self.nsource),BOOT,GEN);assert self.b
            v=View();assert l.atlas_office_selection_begin(self.b,C.byref(self.receipt),C.byref(v))==0
            self.c=l.atlas_office_dialog_choice_create(self.b,C.byref(self.csource));assert self.c
        def issue(self,want='OK',ticket=TICKET,first=0):
            nonlocal checks
            out=C.create_string_buffer(b'x'*208,208);r=l.atlas_office_dialog_choice_issue(self.c,self.n.serial,ticket,first,out,208)
            assert r==CODE[want],(want,r)
            if want=='OK':assert out.raw[:4]==b'DP\x01\x00'
            else:assert out.raw==bytes(208)
            checks+=1;return out.raw
        def resolve(self,want,name=None,ticket=TICKET):
            nonlocal checks
            out=Plan();C.memset(C.byref(out),0xa5,C.sizeof(out));r=l.atlas_office_dialog_choice_resolve(self.c,self.n.serial,ticket,C.byref(out))
            assert r==CODE[want],(want,r)
            if want=='OK':assert out.name.decode()==name and out.notice.serial==self.n.serial and out.replace==0 and pyr(out.receipt)==pyr(self.receipt)
            else:assert bytes(out)==bytes(C.sizeof(out))
            checks+=1
        def close(self):
            l.atlas_office_dialog_choice_destroy(self.c);l.atlas_office_selection_destroy(self.b);l.atlas_store_close(self.s);l.atlas_mount_witness_close(self.w)
    c=Case('normal')
    try:
        c.issue();c.issue('BUSY');c.resolve('STALE_GRANT',ticket=TICKET+1)
        c.choice_pending=False;c.resolve('INCOMPLETE');c.choice_pending=True;c.resolve('OK','B_2.ASH');c.resolve('STALE_GRANT')
        assert c.fs.read()==c.old
    finally:c.close()
    for f,field,value in [('serial','serial',8),('ticket','ticket',9),('owner','owner',9),('profile','profile',2),('mode','mode',1),('bank','bank',0),('save','save',1),('index','index',4),('cancel-index','canceled',1),('cancel-bit','canceled',2)]:
        c=Case(f)
        try:c.issue();setattr(c.r,field,value);c.resolve('STALE_GRANT');c.resolve('STALE_GRANT');assert c.fs.read()==c.old
        finally:c.close()
    for f in ('ambiguous','torn','stale'):
        c=Case(f)
        try:
            c.issue()
            if f=='stale':c.pending=False
            else:c.fault=f
            c.resolve('STALE_GRANT');c.resolve('STALE_GRANT');assert c.fs.read()==c.old
        finally:c.close()
    c=Case('paged',extra=True)
    try:c.issue(first=4);c.r.index=5;c.resolve('OK','F5.ASH');c.issue('STALE_GRANT',ticket=TICKET+1);assert c.fs.read()==c.old
    finally:c.close()
    c=Case('outside-page',extra=True)
    try:c.issue(first=4);c.r.index=1;c.resolve('STALE_GRANT');assert c.fs.read()==c.old
    finally:c.close()
    c=Case('save-existing',save=1)
    try:c.issue();c.resolve('EXISTS');c.resolve('STALE_GRANT');assert c.fs.read()==c.old
    finally:c.close()
    c=Case('cancel',empty=True)
    try:c.issue();c.r.canceled=1;c.r.index=511;c.resolve('ABORTED');c.resolve('STALE_GRANT');assert c.fs.read()==c.old
    finally:c.close()
    for i,path in enumerate(a.trace_result):
        lines=Path(path).read_text().splitlines();assert len(lines)==2
        vals=list(map(int,lines[0].split()));assert len(vals)==9,vals
        serial,ticket,owner,index,profile,mode,bank,save,canceled=vals
        assert ticket==TICKET and mode==2
        c=Case(f'trace{i}',profile,save,serial,owner,bank,empty='empty' in path)
        try:
            c.r=Result(*vals);page=c.issue();assert hashlib.sha256(page).hexdigest()==lines[1],(path,hashlib.sha256(page).hexdigest(),lines[1]);c.resolve('ABORTED' if canceled else 'EXISTS' if save else 'OK',None if canceled or save else 'B_2'+c.ext)
            assert c.fs.read()==c.old
        finally:c.close()
    for i,path in enumerate(a.hot_trace_result):
        lines=Path(path).read_text().splitlines();assert len(lines)==3
        vals=list(map(int,lines[0].split()));assert len(vals)==9
        serial,ticket,owner,index,profile,mode,bank,save,canceled=vals
        meta=json.loads(lines[2]);assert meta['ticket']==ticket==1 and mode==2
        c=Case(f'hot{i}',profile,save,serial,owner,bank,empty='empty' in path,keyseq=meta['keyseq'],ticket=ticket,hot=True)
        try:
            c.r=Result(*vals);page=c.issue(ticket=ticket)
            assert hashlib.sha256(page).hexdigest()==lines[1],(path,hashlib.sha256(page).hexdigest(),lines[1])
            c.resolve('ABORTED' if canceled else 'EXISTS' if save else 'OK',None if canceled or save else 'B'+c.ext,ticket=ticket)
            c.resolve('STALE_GRANT',ticket=ticket);assert c.fs.read()==c.old
        finally:c.close()
    print('PASS',checks,'independently observed row-to-catalog proposal checks,',len(a.trace_result)+len(a.hot_trace_result),'actual native/RTL result vectors; no file mutation')
if __name__=='__main__':main()
