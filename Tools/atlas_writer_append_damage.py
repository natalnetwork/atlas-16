"""Narrow offline Writer append/delete reference; never a physical repair grant.

Only an independently qualified driver may supply complete surface receipts,
actual scanout drain, exact owner/epoch and the pinned image identity. This
reference creates bounded packed-word masks, not MMIO or native ROM code.
Any unknown state falls back to the existing complete renderer.
"""
from dataclasses import dataclass
import hashlib
from atlas_app import AppMachine,GUI
from atlas_native_writer_identity import expected_image
from atlas_atx3_gui_font import encode_font
from atlas_writer_dirty import W,H,STRIDE,NWORDS
PITCH=14

@dataclass(frozen=True)
class Receipt:
 target:int
 generation:int
 epoch:int
 owner:int
 font:str
 frame:object

def static(f):return f.mode,f.labels,f.buttons,f.viewport

def continued(a,b,limit):
 return abs(len(a)-len(b))<=limit and (a.startswith(b) or b.startswith(a))

def plan(back,front,current,font,*,drained,owner,epoch,front_generation,back_generation):
 try:
  # The authority inputs are independent of program-visible fields. A
  # caller must publish current only after successful native presentation.
  if drained is not True or any(type(v) is not int or not 1<=v<=0xffffffff for v in (owner,epoch,front_generation,back_generation)):return None
  if back_generation>=front_generation:return None
  if (back.generation,front.generation)!=(back_generation,front_generation) or current.generation!=front_generation+1 or current.generation>0xffffffff:return None
  if (back.target,front.target,current.target) not in ((0,1,0),(1,0,1)):return None
  digest=hashlib.sha256(encode_font(font)).hexdigest()
  initial=AppMachine(expected_image(),GUI,editor_services=True,editor_open=True).frame
  x,y,w,h=initial.viewport;line=max(17,font.ascent+font.descent);cols=(w-8)//PITCH
  if not (1<=font.ascent<=16 and 17<=line<=32 and 0<=x<x+w<=W and 0<=y<y+h<=H and 8+line<=h):return None
  texts=[]
  for rec in (back,front,current):
   if (rec.owner,rec.epoch,rec.font)!=(owner,epoch,digest) or static(rec.frame)!=static(initial):return None
   v=rec.frame.view
   if v is None or v.caret!=len(v.text) or not len(v.text)<cols or any(not 32<=ord(c)<=126 for c in v.text):return None
   texts.append(v.text)
   # Every active glyph must fit its cell: a negative left bearing or
   # overflowing ink would require a neighboring cell/paper receipt.
   for c in v.text:
    g=font.glyphs[ord(c)];top=font.ascent+g.top
    if any(g.rows) and not (0<=g.left and g.left+g.width<=PITCH and 0<=top and top+g.height<=line and len(g.rows)>=g.height):return None
  old,active,new=texts
  if not (continued(old,active,1) and continued(active,new,1) and continued(old,new,2)):return None
  if old==new:return ()
  start=min(len(old),len(new));end=max(len(old),len(new))+1
  if end-start>3:return None
  px=x+4;py=y+4;words={}
  # Construct just the changed tail cells. No sampling or copying the
  # active front; reconstruct old and new cell from exact font + white.
  # The old image must be independently qualified (not guessed by app).
  def cell(text,col):
   pixels=[bytearray([255])*PITCH for _ in range(line)]
   if col<len(text):
    g=font.glyphs[ord(text[col])];top=font.ascent+g.top
    for dy,mask in enumerate(g.rows[:g.height]):
     for dx in range(g.width):
      if mask>>dx&1:pixels[top+dy][g.left+dx]=0
   if col==len(text):
    for row in pixels:row[:2]=b'\x16\x16'
   return pixels
  for col in range(start,end):
   prior=cell(old,col);pixels=cell(new,col)
   for dy,row in enumerate(pixels):
    for dx,color in enumerate(row):
     if prior[dy][dx]==color:continue
     xx=px+col*PITCH+dx;yy=py+dy
     if not (x+4<=xx<x+w-4 and y+4<=yy<y+h-4):return None
     addr=yy*STRIDE+xx//2;mask=255 if xx&1 else 65280;value=color if xx&1 else color<<8
     prior_mask,prior_value=words.get(addr,(0,0))
     if prior_mask&mask:return None
     words[addr]=prior_mask|mask,prior_value|value
  if len(words)>512 or any(not 0<=a<NWORDS for a in words):return None
  return tuple((a,m,v) for a,(m,v) in sorted(words.items()))
 except (ValueError,TypeError,AttributeError,IndexError,KeyError,OverflowError):return None
