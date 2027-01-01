"""Capture-only reference for a proposed Writer receipt lifetime.

This never selects a bank, emits a repair operation or confers authority.
Witness fields must be supplied by independently verified native frame /
owner / drain logic, not by an app or untrusted RAM. A new approved
lifetime is required after invalidation; ordinary full redraws remain safe
only under the existing renderer's own authority.
"""
from dataclasses import dataclass
import re
from atlas_app import AppMachine,GUI,Frame,TextView
from atlas_native_writer_identity import expected_image
from atlas_writer_append_damage import Receipt,static

@dataclass(frozen=True)
class Witness:
    target:int
    generation:int
    epoch:int
    owner:int
    font:str
    acknowledged:bool
    drained:bool
    restored:bool
    full_render:bool

def uint32(v):return type(v) is int and 1<=v<=0xffffffff

def digest(s):return isinstance(s,str) and re.fullmatch('[0-9a-f]{64}',s) is not None and s!='0'*64

class CaptureCache:
    def __init__(self,owner,epoch,font):
        if not uint32(owner) or not uint32(epoch) or not digest(font):raise ValueError('receipt lifetime')
        self._owner=owner;self._epoch=epoch;self._font=font
        self._front=None;self._receipts={};self._invalid=False
        self._initial=AppMachine(expected_image(),GUI,editor_services=True,editor_open=True).frame
    @property
    def invalid(self):return self._invalid
    def invalidate(self):
        self._invalid=True;self._front=None;self._receipts.clear()
    def _live(self,w):
        return (not self._invalid and type(w) is Witness and type(w.target) is int and w.target in (0,1) and uint32(w.generation)
            and type(w.owner) is int and type(w.epoch) is int and (w.owner,w.epoch,w.font)==(self._owner,self._epoch,self._font)
            and w.acknowledged is True and w.drained is True and w.restored is True and w.full_render is True)
    def _matches(self,r,w):
        if type(r) is not Receipt or type(r.target) is not int or not uint32(r.generation) or not uint32(r.owner) or not uint32(r.epoch):return False
        if (r.target,r.generation,r.owner,r.epoch,r.font)!=(w.target,w.generation,w.owner,w.epoch,w.font):return False
        if type(r.frame) is not Frame or static(r.frame)!=static(self._initial) or type(r.frame.view) is not TextView:return False
        view=r.frame.view
        return type(view.text) is str and type(view.caret) is int and view.caret==len(view.text) and len(view.text)<56 and all(32<=ord(c)<=126 for c in view.text)
    def capture(self,r,w):
        if not self._live(w) or not self._matches(r,w):self.invalidate();return False
        if self._front is not None and (r.target==self._front.target or r.generation!=self._front.generation+1):
            self.invalidate();return False
        self._receipts[r.target]=r;self._front=r;return True
    def pair(self,w):
        # Pair is only reference data. In particular it cannot authorize
        # an operation on the back bank or on the displayed surface.
        if self._invalid:return None
        if not self._live(w):self.invalidate();return None
        if self._front is None:return None
        if not self._matches(self._front,w):self.invalidate();return None
        back=self._receipts.get(1-w.target)
        if back is None:return None
        if back.generation+1!=w.generation:self.invalidate();return None
        return back,self._front
