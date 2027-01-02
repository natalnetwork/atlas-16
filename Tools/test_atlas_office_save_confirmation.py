"""Trusted SAVE overwrite proposal only; no storage grant or write."""
import ctypes as C,os,tempfile
from pathlib import Path
from test_atlas_native_office_dialog_choice import Result,ChoiceSource,CHOICE,BOOT,GEN,TICKET
from test_atlas_native_office_selection import Notice,Source,View,Plan,OBS
from test_atlas_file_store import build,load,HOOK
from test_atlas_file_mount_store import GUARD
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,Rcp,rcp,CODE,pyr
P=C.c_void_p
class Confirmation(C.Structure):
    _fields_=[('selection',Result),('nonce',C.c_uint32),('key_sequence',C.c_uint16),('approved',C.c_uint8),('name',C.c_char*17)]
CONFIRM=C.CFUNCTYPE(C.c_int,P,C.c_uint32,C.c_uint32,C.POINTER(Confirmation))
class ConfirmationSource(C.Structure):_fields_=[('context',P),('observe',CONFIRM)]
def main():
 with tempfile.TemporaryDirectory() as td:
    d=Path(td);src=ROOT/'Software/tools';so=d/'choice.so'
    build(so,flags=(str(src/'atlas_native_office_selection.c'),os.environ.get('ATLAS_SAVE_CONFIRM_SOURCE',str(src/'atlas_native_office_dialog_choice.c')),str(src/'atlas_file_mount_witness.c')))
    l=load(so)
    for name,args,ret in (
        ('atlas_mount_witness_open',[C.c_char_p,C.POINTER(P)],C.c_int),('atlas_mount_witness_dup_fd',[P],C.c_int),('atlas_mount_witness_close',[P],None),
        ('atlas_store_open_guarded',[C.c_int,C.c_uint,C.POINTER(C.c_uint16),C.c_size_t,C.POINTER(C.c_uint16),C.c_size_t,HOOK,P,GUARD,P,C.POINTER(P)],C.c_uint16),
        ('atlas_office_selection_create',[P,C.POINTER(Source),C.c_uint64,C.c_uint64],P),('atlas_office_selection_begin',[P,C.POINTER(Rcp),C.POINTER(View)],C.c_uint16),('atlas_office_selection_destroy',[P],None),
        ('atlas_office_dialog_choice_create',[P,C.POINTER(ChoiceSource)],P),
        ('atlas_office_dialog_choice_create_with_confirmation',[P,C.POINTER(ChoiceSource),C.POINTER(ConfirmationSource)],P),
        ('atlas_office_dialog_choice_issue',[P,C.c_uint32,C.c_uint32,C.c_uint16,P,C.c_size_t],C.c_uint16),
        ('atlas_office_dialog_choice_resolve',[P,C.c_uint32,C.c_uint32,C.POINTER(Plan)],C.c_uint16),
        ('atlas_office_dialog_choice_resolve_overwrite',[P,C.c_uint32,C.c_uint32,C.POINTER(Plan)],C.c_uint16),
        ('atlas_office_dialog_choice_resolve_new_save',[P,C.c_uint32,C.c_uint32,C.POINTER(Plan)],C.c_uint16),('atlas_office_dialog_choice_destroy',[P],None)):
        f=getattr(l,name);f.argtypes=args;f.restype=ret
    cases=0
    class Case:
        def __init__(self,tag,save=1,legacy=False,new_file=False,profile=1,empty=False):
            self.ext=b'.ASH' if profile==1 else b'.ADB'
            files={} if empty else {n+self.ext.decode():v for n,v in (('A',b'a'),('B',b'b'),('C',b'c'))}
            self.fs=GenerationStore.initialize(d/tag,build_image(files));self.old=self.fs.read();self.receipt=rcp(self.old.receipt)
            self.w=P();self.s=P();assert l.atlas_mount_witness_open(os.fsencode(d/tag),C.byref(self.w))==0
            fd=l.atlas_mount_witness_dup_fd(self.w);self.guard=GUARD(('atlas_mount_witness_guard',l));self.hook=HOOK()
            try:assert l.atlas_store_open_guarded(fd,3,None,0,None,0,self.hook,None,self.guard,self.w,C.byref(self.s))==0
            finally:os.close(fd)
            self.n=Notice(BOOT,GEN,1,8,5,profile,2,1,save);self.r=Result(1,TICKET,8,510 if new_file else 1,profile,2,1,save,0)
            self.cf=Confirmation(self.r,1,6,1,(b'NEW' if new_file else b'B')+self.ext);self.pending=True;self.has_confirm=True;self.mode=None;self.reads=0;self.confirms=0
            @OBS
            def notice(_,serial,out):
                if not self.pending or serial not in (0,self.n.serial):return 0
                out[0]=self.n;return 1
            @CHOICE
            def choice(_,serial,ticket,out):
                self.reads+=1;out[0]=self.r
                if self.mode=='changed-result' and self.reads>2:out.contents.index=2
                return 1
            @CONFIRM
            def confirm(_,serial,ticket,out):
                self.confirms+=1
                if not self.has_confirm:return 0
                if self.mode=='ambiguous':return -1
                out[0]=self.cf
                if self.mode=='torn' and self.confirms%2==0:out.contents.approved=0
                if self.mode=='torn-name' and self.confirms%2==0:out.contents.name=b'OTHER.ASH'
                return 1
            self.ns=Source(None,notice);self.rs=ChoiceSource(None,choice);self.cs=ConfirmationSource(None,confirm)
            self.b=l.atlas_office_selection_create(self.s,C.byref(self.ns),BOOT,GEN);assert self.b
            self.c=(l.atlas_office_dialog_choice_create(self.b,C.byref(self.rs)) if legacy else l.atlas_office_dialog_choice_create_with_confirmation(self.b,C.byref(self.rs),C.byref(self.cs)));assert self.c
            self.issue()
        def issue(self):
            v=View();assert l.atlas_office_selection_begin(self.b,C.byref(self.receipt),C.byref(v))==0
            page=C.create_string_buffer(208);assert l.atlas_office_dialog_choice_issue(self.c,self.n.serial,self.r.ticket,0,page,208)==0
        def resolve(self,want,ordinary=False,new_file=False):
            nonlocal cases
            out=Plan();C.memset(C.byref(out),0xa5,C.sizeof(out))
            fn=(l.atlas_office_dialog_choice_resolve if ordinary else l.atlas_office_dialog_choice_resolve_new_save if new_file else l.atlas_office_dialog_choice_resolve_overwrite)
            rc=fn(self.c,self.n.serial,self.r.ticket,C.byref(out))
            assert rc==CODE[want],(want,rc)
            if want=='OK':assert out.replace==int(not new_file) and out.name==(b'NEW' if new_file else b'B')+self.ext and pyr(out.receipt)==pyr(self.receipt)
            else:assert bytes(out)==bytes(C.sizeof(out))
            assert self.fs.read()==self.old;cases+=1
        def setname(self,name):
            p=C.addressof(self.cf)+Confirmation.name.offset;C.memset(p,0,17);C.memmove(p,name,len(name))
        def next(self,nonce):
            self.n.serial+=1;self.n.key_sequence+=2;self.r.serial+=1;self.r.ticket+=1
            self.cf=Confirmation(self.r,nonce,self.n.key_sequence+1,1,b'B.ASH');self.issue()
        def close(self):
            l.atlas_office_dialog_choice_destroy(self.c);l.atlas_office_selection_destroy(self.b);l.atlas_store_close(self.s);l.atlas_mount_witness_close(self.w)
    c=Case('good')
    try:
        c.has_confirm=False;c.resolve('INCOMPLETE');c.has_confirm=True;c.resolve('OK');c.resolve('STALE_GRANT')
        c.next(2);c.resolve('OK');c.next(2);c.resolve('STALE_GRANT');c.resolve('STALE_GRANT')
    finally:c.close()
    c=Case('pending-row-drift')
    try:
        c.has_confirm=False;c.resolve('INCOMPLETE')
        c.r.index=2;c.cf.selection.index=2;c.cf.name=b'C.ASH';c.has_confirm=True;c.resolve('STALE_GRANT');c.resolve('STALE_GRANT')
    finally:c.close()
    for label in ('reject','ambiguous','torn','changed-result','wrong-row','wrong-owner','wrong-ticket','wrong-mode','wrong-bank','wrong-profile','wrong-save','wrong-name','old-key','zero-nonce','bad-decision','stale-notice','ordinary','legacy','not-save'):
        c=Case(label,save=int(label!='not-save'),legacy=label=='legacy')
        try:
            if label=='reject':c.cf.approved=0;want='ABORTED'
            elif label in ('ambiguous','torn','changed-result'):c.mode=label;want='STALE_GRANT'
            elif label.startswith('wrong-') and label!='wrong-name':
                k={'row':'index'}.get(label[6:],label[6:]);setattr(c.cf.selection,k,getattr(c.cf.selection,k)^1);want='STALE_GRANT'
            elif label=='wrong-name':c.cf.name=b'C.ASH';want='STALE_GRANT'
            elif label=='old-key':c.cf.key_sequence=c.n.key_sequence;want='STALE_GRANT'
            elif label=='zero-nonce':c.cf.nonce=0;want='STALE_GRANT'
            elif label=='bad-decision':c.cf.approved=2;want='STALE_GRANT'
            elif label=='stale-notice':c.pending=False;want='STALE_GRANT'
            elif label=='ordinary':want='EXISTS'
            elif label=='legacy':want='INVALID_REQUEST'
            else:want='BAD_REPLACE'
            c.resolve(want,ordinary=label=='ordinary')
            if label!='legacy':c.resolve('STALE_GRANT')
        finally:c.close()
    for label in ('new-good','new-pending','new-abort','new-existing','new-bad-extension','new-name-traversal','new-lowercase','new-torn-name','new-hidden-suffix','new-no-terminator','new-ordinary','new-overwrite','new-old-row'):
        c=Case(label,new_file=label!='new-old-row')
        try:
            want='OK'
            if label=='new-pending':c.has_confirm=False;c.resolve('INCOMPLETE',new_file=True);c.has_confirm=True
            if label=='new-abort':c.cf.approved=0;c.setname(b'');want='ABORTED'
            if label=='new-existing':c.setname(b'B.ASH');want='EXISTS'
            if label=='new-bad-extension':c.setname(b'NEW.ADB');want='BAD_NAME'
            if label=='new-name-traversal':c.setname(b'../X.ASH');want='BAD_NAME'
            if label=='new-lowercase':c.setname(b'new.ASH');want='BAD_NAME'
            if label=='new-torn-name':c.mode='torn-name';want='STALE_GRANT'
            if label=='new-hidden-suffix':c.setname(b'NEW.ASH\0X');want='STALE_GRANT'
            if label=='new-no-terminator':c.setname(b'12345678901234567');want='STALE_GRANT'
            if label in ('new-ordinary','new-overwrite','new-old-row'):want='STALE_GRANT'
            c.resolve(want,ordinary=label=='new-ordinary',new_file=label not in ('new-ordinary','new-overwrite'))
            c.resolve('STALE_GRANT',new_file=True)
        finally:c.close()
    for profile in (1,2,3):
        c=Case('new-empty-'+str(profile),new_file=True,profile=profile,empty=True)
        try:c.resolve('OK',new_file=True);c.resolve('STALE_GRANT',new_file=True)
        finally:c.close()
        if profile!=1:
            c=Case('overwrite-db-'+str(profile),profile=profile)
            try:c.resolve('OK');c.resolve('STALE_GRANT')
            finally:c.close()
    print('PASS',cases,'explicit new SAVE and overwrite proposal checks; no grant or file mutation')
if __name__=='__main__':main()
