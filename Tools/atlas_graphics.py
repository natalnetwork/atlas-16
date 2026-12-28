"""M7a1: bounded Atlas16 RGB332 rectangle planning, independent of hardware I/O."""
from dataclasses import dataclass

WIDTH=512
HEIGHT=256
ROW_WORDS=256
SURFACE_BASES=(0x10000,0x20000)

@dataclass(frozen=True)
class Geometry:
    width:int
    height:int
    row_words:int
    bases:tuple[int,int]

LEGACY=Geometry(WIDTH,HEIGHT,ROW_WORDS,SURFACE_BASES)
# Candidate exclusive software allocation for the experimental wide
# profile. Legacy and wide graphics allocations must not coexist.
WIDE_720=Geometry(720,480,360,(0x10000,0x40000))
# Native 720p output uses an 854x480 logical surface. Both candidate
# surfaces lie above the default boot scanout (0..0x3209f), remain
# bank-aligned and do not overlap the prospective sprite tile region.
# Software ownership only; no reservation/permission is created here.
NATIVE_854=Geometry(854,480,427,(0x40000,0x80000))

def require(condition,message):
    if not condition:raise ValueError(message)

def integer(n):
    return isinstance(n,int) and not isinstance(n,bool)

@dataclass(frozen=True)
class Rect:
    x:int
    y:int
    w:int
    h:int
    def validate(self):
        require(all(integer(n) for n in (self.x,self.y,self.w,self.h)),'integer coordinates required')
        require(-32768<=self.x<=32767 and -32768<=self.y<=32767,'coordinate range')
        require(0<=self.w<=32767 and 0<=self.h<=32767,'dimension range')

@dataclass(frozen=True)
class Edge:
    word:int
    height:int
    color:int

@dataclass(frozen=True)
class Blit:
    word:int
    width:int
    height:int
    color:int

@dataclass(frozen=True)
class FillPlan:
    edge:Edge|None=None
    blit:Blit|None=None

def validate_surface(base,geometry=LEGACY):
    require(geometry in (LEGACY,WIDE_720,NATIVE_854),'unknown graphics geometry')
    require(integer(base) and base in geometry.bases,'not an Atlas graphics surface')

def pixel_word(base,x,y,geometry=LEGACY):
    validate_surface(base,geometry)
    require(integer(x) and integer(y) and 0<=x<geometry.width and 0<=y<geometry.height,'pixel outside surface')
    addr=base+y*geometry.row_words+x//2
    return addr,x%2==0,addr>>12,0x7000+(addr&0xfff)

def rgb332(r,g,b):
    require(all(integer(n) and 0<=n<=255 for n in (r,g,b)),'RGB channel range')
    return (r&0xe0)|((g>>3)&0x1c)|(b>>6)

def plan_fill(base,rect,color,clip=None,geometry=LEGACY):
    """Clip first, then generate at most an odd-left strip and one DMA fill."""
    validate_surface(base,geometry)
    require(isinstance(rect,Rect) and (clip is None or isinstance(clip,Rect)),'rectangle required')
    require(integer(color) and 0<=color<=255,'RGB332 byte range')
    rect.validate()
    x0=max(0,rect.x);y0=max(0,rect.y)
    x1=min(geometry.width,rect.x+rect.w);y1=min(geometry.height,rect.y+rect.h)
    if clip is not None:
        clip.validate()
        x0=max(x0,clip.x);y0=max(y0,clip.y)
        x1=min(x1,clip.x+clip.w);y1=min(y1,clip.y+clip.h)
    if x0>=x1 or y0>=y1:return FillPlan()
    edge=None;blit=None
    if x0%2:
        edge=Edge(pixel_word(base,x0,y0,geometry)[0],y1-y0,color)
        x0+=1
    if x0<x1:
        blit=Blit(pixel_word(base,x0,y0,geometry)[0],x1-x0,y1-y0,color)
    return FillPlan(edge,blit)
