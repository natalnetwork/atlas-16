"""Proposed 16-word phase-local receipt metadata, pure reference only.

Bank222 is unallocated. All transition witnesses are from a trusted native
caller to be established later, not guest data. No surface or write grant.
"""
from dataclasses import dataclass,replace
MAX=0xffffffff
MAGIC=0x5752
def u32(x):return type(x) is int and 1<=x<=MAX
def word(x):return type(x) is int and 0<=x<=65535
def split(x):return (x&65535,x>>16)
def join(a,b):return a|(b<<16)
@dataclass(frozen=True)
class Marker:
 owner:int
 epoch:int
 font:int
 generation:int=0
 gens:tuple=(0,0)
 front:int=2
 pending:int|None=None
 def valid(self):
  if not (word(self.owner) and self.owner and u32(self.epoch) and type(self.font) is int and self.font in (0,1) and type(self.generation) is int and 0<=self.generation<=MAX and type(self.front) is int and self.front in (0,1,2) and (self.pending is None or type(self.pending) is int and self.pending in (0,1)) and isinstance(self.gens,tuple) and len(self.gens)==2 and all(type(g) is int and 0<=g<=self.generation for g in self.gens)):return False
  if self.front==2 and any(self.gens):return False
  if self.pending is not None and (not self.generation or self.gens[self.pending] or self.pending==self.front):return False
  if self.gens[0] and self.gens[0]==self.gens[1]:return False
  return True
 def pack(self):
  if not self.valid():raise ValueError('invalid phase marker')
  valid=(1 if self.gens[0] else 0)|(2 if self.gens[1] else 0)
  return (MAGIC,self.owner,*split(self.epoch),*split(self.generation),valid,*split(self.gens[0]),*split(self.gens[1]),self.front,0 if self.pending is None else self.pending+1,*split(self.generation if self.pending is not None else 0),self.font)
 @classmethod
 def parse(cls,w):
  if len(w)!=16 or any(not word(a) for a in w):raise ValueError('marker encoding')
  if not any(w):return None
  if w[0]!=MAGIC or w[6]>3 or w[12]>2:raise ValueError('marker header')
  g=join(w[4],w[5]);a,b=join(w[7],w[8]),join(w[9],w[10]);p=None if not w[12] else w[12]-1
  m=cls(w[1],join(w[2],w[3]),w[15],g,(a,b),w[11],p)
  if not m.valid() or m.pack()!=tuple(w):raise ValueError('marker invariant')
  return m
 def same(self,owner,epoch,font):return self.valid() and (self.owner,self.epoch,self.font)==(owner,epoch,font)
 def prepare(self,owner,epoch,font,front,target,*,trusted,drained):
  if trusted is not True or drained is not True or not self.same(owner,epoch,font) or self.pending is not None or self.generation==MAX or type(front) is not int or front not in (0,1,2) or type(target) is not int or target not in (0,1) or target==front or self.front!=front:return None
  gs=list(self.gens);gs[target]=0
  return replace(self,generation=self.generation+1,gens=tuple(gs),pending=target)
 def commit(self,owner,epoch,font,target,generation,front,*,trusted,verified,drained):
  if trusted is not True or verified is not True or drained is not True or not self.same(owner,epoch,font) or self.pending!=target or type(target) is not int or target not in (0,1) or not u32(generation) or generation!=self.generation or type(front) is not int or front!=target:return None
  gs=list(self.gens);gs[target]=generation
  return replace(self,gens=tuple(gs),front=target,pending=None)
 def abort(self,*,trusted,uncertain):
  if trusted is not True or uncertain is not False or not self.valid() or self.pending is None:return None
  return replace(self,pending=None)
 def drop(self,owner,epoch,font,front,*,trusted,drained):
  # A full frame did present, but no usable receipt was captured. Unlike
  # ordinary abort, the actual acknowledged front changed. Retain the
  # consumed generation without preserving any old receipt or pending bit.
  if trusted is not True or drained is not True or not self.same(owner,epoch,font) or type(front) is not int or front not in (0,1):return None
  return replace(self,gens=(0,0),front=front,pending=None)
 def rebind(self,owner,epoch,font,front,*,trusted,drained):
  # Same volatile owner lifetime, newly observed GUI front/font. A font
  # or mode transition invalidates both receipts; generation never resets.
  if trusted is not True or drained is not True or not self.valid() or (self.owner,self.epoch)!=(owner,epoch) or type(font) is not int or font not in (0,1) or type(front) is not int or front not in (0,1):return None
  return replace(self,font=font,gens=(0,0),front=front,pending=None)
 def pair(self,owner,epoch,font,front,*,trusted,drained,font_exact):
  if trusted is not True or drained is not True or font_exact is not True or not self.same(owner,epoch,font) or self.pending is not None or front!=self.front or type(front) is not int or front not in (0,1):return None
  back=1-front;g0,g1=self.gens[back],self.gens[front]
  return (back,g0,front,g1) if g0 and g1==g0+1 and g1==self.generation else None
def begin(owner,epoch,font,front,*,trusted):
 if trusted is not True:return None
 m=Marker(owner,epoch,font,front=front)
 return m if m.valid() else None
