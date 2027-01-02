"""Test-only persistent guarded store and real C dialog binder.

The notice observation callback is supplied by the actual AOI1 C/RTL
test. The choice observation is a separate independent simulated
snapshot of the held CPU-domain result, not a production result CDC.
"""
import ctypes as C
import os
from pathlib import Path
from test_atlas_file_store import build, load, HOOK
from test_atlas_file_mount_store import GUARD
from test_atlas_file_rpc import ROOT, GenerationStore, build_image, Rcp, rcp, pyr, CODE
from test_atlas_native_office_selection import OBS, Source, View, Plan
from test_atlas_native_office_dialog_choice import CHOICE, ChoiceSource, Result
from test_atlas_native_office_dialog_page import oracle
P=C.c_void_p

class GuardedChoice:
    def __init__(self, directory, files, notice_cb, choice_cb, *, lib=None, existing=None, boot=77):
        self.directory=Path(directory)
        so=self.directory.with_suffix('.so')
        src=ROOT/'Software/tools'
        if lib is None:
            build(so,flags=tuple(str(src/x) for x in (
                'atlas_native_office_selection.c','atlas_native_office_dialog_choice.c',
                'atlas_file_mount_witness.c')))
            lib=load(so)
        self.l=l=lib
        l.atlas_mount_witness_open.argtypes=[C.c_char_p,C.POINTER(P)];l.atlas_mount_witness_open.restype=C.c_int
        l.atlas_mount_witness_dup_fd.argtypes=[P];l.atlas_mount_witness_dup_fd.restype=C.c_int
        l.atlas_mount_witness_close.argtypes=[P];l.atlas_mount_witness_close.restype=None
        l.atlas_store_open_guarded.argtypes=[C.c_int,C.c_uint,C.POINTER(C.c_uint16),C.c_size_t,C.POINTER(C.c_uint16),C.c_size_t,HOOK,P,GUARD,P,C.POINTER(P)];l.atlas_store_open_guarded.restype=C.c_uint16
        l.atlas_office_selection_create.argtypes=[P,C.POINTER(Source),C.c_uint64,C.c_uint64];l.atlas_office_selection_create.restype=P
        l.atlas_office_selection_begin.argtypes=[P,C.POINTER(Rcp),C.POINTER(View)];l.atlas_office_selection_begin.restype=C.c_uint16
        l.atlas_office_selection_destroy.argtypes=[P];l.atlas_office_selection_destroy.restype=None
        l.atlas_office_dialog_choice_create.argtypes=[P,C.POINTER(ChoiceSource)];l.atlas_office_dialog_choice_create.restype=P
        l.atlas_office_dialog_choice_issue.argtypes=[P,C.c_uint32,C.c_uint32,C.c_uint16,P,C.c_size_t];l.atlas_office_dialog_choice_issue.restype=C.c_uint16
        l.atlas_office_dialog_choice_resolve.argtypes=[P,C.c_uint32,C.c_uint32,C.POINTER(Plan)];l.atlas_office_dialog_choice_resolve.restype=C.c_uint16
        l.atlas_office_dialog_choice_destroy.argtypes=[P];l.atlas_office_dialog_choice_destroy.restype=None
        self.files=files;self.fs=existing if existing is not None else GenerationStore.initialize(self.directory,build_image(files));self.old=self.fs.read();self.receipt=rcp(self.old.receipt)
        self.w=P();self.s=P();self.b=None;self.c=None;self.nsource=Source(None,notice_cb);self.csource=ChoiceSource(None,choice_cb)
        self.guard=GUARD(('atlas_mount_witness_guard',l));self.hook=HOOK()
        try:
            assert l.atlas_mount_witness_open(os.fsencode(self.directory),C.byref(self.w))==0
            fd=l.atlas_mount_witness_dup_fd(self.w);assert fd>=0
            try:assert l.atlas_store_open_guarded(fd,3,None,0,None,0,self.hook,None,self.guard,self.w,C.byref(self.s))==0
            finally:os.close(fd)
            self.b=l.atlas_office_selection_create(self.s,C.byref(self.nsource),boot,88);assert self.b
            self.c=l.atlas_office_dialog_choice_create(self.b,C.byref(self.csource));assert self.c
        except BaseException:
            self.close()
            raise
    def issue(self, notice, ticket, first=0):
        view=View();assert self.l.atlas_office_selection_begin(self.b,C.byref(self.receipt),C.byref(view))==CODE['OK']
        assert bytes(view.notice)==bytes(notice) and pyr(view.receipt)==pyr(self.receipt)
        data=C.create_string_buffer(208)
        assert self.l.atlas_office_dialog_choice_issue(self.c,notice.serial,ticket,first,data,208)==CODE['OK']
        assert data.raw==oracle(self.receipt,notice,self.files,first)
        assert self.fs.read()==self.old
        return data.raw
    def resolve(self, notice,ticket,expected,name=None):
        p=Plan();C.memset(C.byref(p),0xa5,C.sizeof(p))
        rc=self.l.atlas_office_dialog_choice_resolve(self.c,notice.serial,ticket,C.byref(p))
        assert rc==CODE[expected],(expected,rc)
        if expected=='OK':
            assert p.name.decode()==name and p.replace==0 and bytes(p.notice)==bytes(notice) and pyr(p.receipt)==pyr(self.receipt)
        else:assert bytes(p)==bytes(C.sizeof(p))
        assert self.fs.read()==self.old
        return p
    def close(self):
        if self.c:self.l.atlas_office_dialog_choice_destroy(self.c);self.c=None
        if self.b:self.l.atlas_office_selection_destroy(self.b);self.b=None
        if self.s:self.l.atlas_store_close(self.s);self.s=P()
        if self.w:self.l.atlas_mount_witness_close(self.w);self.w=P()
