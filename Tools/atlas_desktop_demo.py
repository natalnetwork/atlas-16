#!/usr/bin/env python3
"""Native AtlasOS desktop display demo: trusted guest draw commands.

Produces a standalone experimental ROM and exact host reference raster.
No physical programming, OS filesystem update, or new application SYS.
"""
from pathlib import Path
from dataclasses import dataclass
import argparse,hashlib,json,sys
from PIL import Image
from atlas_graphics_font import import_font
from atlas_desktop_layout import WINDOW,LANGUAGE_BUTTONS
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/tools'))
from hackasm import first_pass,second_pass
W,H=854,480
@dataclass(frozen=True)
class Rect:
    x:int;y:int;w:int;h:int;color:int
@dataclass(frozen=True)
class GlyphDraw:
    x:int;y:int;w:int;h:int;color:int
    rows:tuple[int,...]

@dataclass(frozen=True)
class TextRun:
    x:int;y:int;color:int
    glyphs:tuple

def scene(font,*,escape=False,text_runs=False,launcher=False,direct_menu=False):
    """Original low-color desktop chrome, deterministic logical geometry."""
    cmds=[]
    ink=0x00;white=0xff;paper=0xdb;chrome=0xb6;shadow=0x49
    desktop=0x2d;title=0x0a;yellow=0xfc
    def rect(x,y,w,h,c):
        if not (w>0 and h>0 and 0<=x<x+w<=W and 0<=y<y+h<=H and 0<=c<=255):raise ValueError('scene rectangle outside frame')
        cmds.append(Rect(x,y,w,h,c))
    def label(x,y,text,c,*,center=False):
        if center:x-=sum(font.glyphs[ord(ch)].advance for ch in text)//2
        start=x;glyphs=[]
        for ch in text:
            g=font.glyphs[ord(ch)];gx=x+g.left;gy=y+g.top
            if any(g.rows):
                if not (0<=gx<gx+g.width<=W and 0<=gy<gy+g.height<=H):raise ValueError('scene glyph outside frame')
                if text_runs:
                    glyphs.append((g.width,g.height,g.left,g.top,g.advance,*g.rows[:g.height]))
                else:cmds.append(GlyphDraw(gx,gy,g.width,g.height,c,g.rows))
            elif text_runs:glyphs.append((0,0,0,0,g.advance))
            x+=g.advance
        if text_runs and glyphs:cmds.append(TextRun(start,y,c,tuple(glyphs)))
    # The first full-screen CLEAR establishes every back pixel.
    rect(0,0,W,H,desktop)
    rect(0,0,W,26,paper);rect(0,25,W,1,ink)
    rect(0,0,118,25,title);label(12,17,'ATLAS16',white)
    label(132,17,'Files' if launcher else 'File',ink);label(196,17,'Calc' if launcher else 'Tools',ink);label(262,17,'Terminal' if launcher else 'System',ink)
    if direct_menu:label(356,17,'Text mode',ink)
    label(774,17,'Hack+',ink)
    # Bottom status bar, deliberately static in this milestone.
    rect(0,454,W,26,paper);rect(0,454,W,1,ink)
    label(12,472,'AtlasOS 0.1',ink);label(690,472,'854x480 / 720p',ink)
    if escape:label(W//2,472,'Text mode: menu' if direct_menu else 'Esc: text mode',ink,center=True)
    # Disk icon (original geometric design).
    rect(35,63,48,36,ink);rect(37,65,44,32,chrome)
    rect(42,65,32,10,title);rect(48,69,19,3,paper)
    rect(44,84,29,10,paper);rect(49,86,19,2,shadow)
    label(59,117,'Files' if launcher else 'Disk',white,center=True)
    # Terminal icon, amber-on-blue screen.
    rect(34,143,50,36,ink);rect(37,146,44,28,title)
    label(43,164,'>_',yellow);rect(54,179,10,5,ink);rect(44,184,30,3,chrome)
    label(59,205,'Terminal',white,center=True)
    # A source-code document.
    rect(41,234,36,44,ink);rect(43,236,32,40,paper);rect(43,236,32,10,title)
    rect(48,250,20,2,shadow);rect(48,256,15,2,shadow);rect(48,262,18,2,shadow)
    label(59,296,'Editor' if launcher else 'BASIC',white,center=True)
    # Main information window; shadow strips instead of drawing a hidden
    # full second window, preserving native bus budget.
    x,y,ww,hh=WINDOW
    rect(x+6,y+hh,ww,6,shadow);rect(x+ww,y+6,6,hh,shadow)
    rect(x,y,ww,hh,ink);rect(x+2,y+2,ww-4,hh-4,paper)
    rect(x+2,y+2,ww-4,24,title);label(x+12,y+19,'AtlasOS',white)
    if not direct_menu:rect(x+ww-23,y+5,17,17,chrome);label(x+ww-14,y+18,'X',ink,center=True)
    label(x+18,y+52,'Atlas16',ink)
    label(x+18,y+76,'Hack+ Computer',shadow)
    rect(x+18,y+87,ww-36,1,shadow)
    label(x+18,y+113,'CPU   Hack+ / 16 bit',ink)
    label(x+18,y+137,'RAM   128 MiB DDR3',ink)
    label(x+18,y+161,'Video RGB332',ink)
    label(x+18,y+193,'Apps' if launcher else 'Languages',shadow)
    for bx,text in (tuple((r[0],name) for r,name in zip(LANGUAGE_BUTTONS,('Editor','Writer','Calc'))) if launcher else LANGUAGE_BUTTONS):
        rect(bx,y+205,100,34,ink);rect(bx+1,y+206,98,32,chrome)
        rect(bx+1,y+206,98,1,white);rect(bx+1,y+207,1,29,white)
        label(bx+50,y+226,text,ink,center=True)
    label(x+18,y+270,'Click to open' if launcher else 'Native GUI demo',shadow)
    return cmds

def render(commands):
    pixels=bytearray(W*H)
    for c in commands:
        if isinstance(c,Rect):
            stride=bytes([c.color])*c.w
            for y in range(c.y,c.y+c.h):pixels[y*W+c.x:y*W+c.x+c.w]=stride
        else:
            for yy,row in enumerate(c.rows[:c.h]):
                for xx in range(c.w):
                    if row>>xx&1:pixels[(c.y+yy)*W+c.x+xx]=c.color
    return bytes(pixels)
def rgb332(c):
    r=c>>5;g=(c>>2)&7;b=c&3
    return bytes(((r<<5)|(r<<2)|(r>>1),(g<<5)|(g<<2)|(g>>1),b*85))
def raster720(logical):
    if len(logical)!=W*H:raise ValueError('incorrect native raster size')
    palette=tuple(rgb332(c) for c in range(256));xmap=[x*427//640 for x in range(1280)]
    raw=b''.join(b''.join(palette[logical[(y*2//3)*W+x]] for x in xmap) for y in range(720))
    return Image.frombytes('RGB',(1280,720),raw)
def store(lines,address,value):
    value&=65535
    if value in (0,1,65535):lines.extend([f'@{address}',f'M={-1 if value==65535 else value}'])
    else:lines.extend([f'@{value if value<32768 else 65535-value}', 'D=A' if value<32768 else 'D=!A',f'@{address}','M=D'])
def _grouped_store(lines,fields):
    """Fixed RAM fields only: share D loads for identical word literals."""
    groups={}
    for address,value in fields:
        groups.setdefault(value&65535,[]).append(address)
    for value,addresses in groups.items():
        if value in (0,1,65535):
            for address in addresses:store(lines,address,value)
        else:
            lines += [f'@{value if value<32768 else 65535-value}', 'D=A' if value<32768 else 'D=!A']
            for address in addresses:lines += [f'@{address}','M=D']

def streamline_draw_asm(commands):
    """Trusted static call stream; only cache parameters preserved by ABI.

    Every entry starts with unknown input state: first glyph and first
    rectangle initialize all active fields. GFX_NATIVE_GLYPH preserves
    glyph inputs/rows, but clobbers rectangle inputs via FILL. Rectangle
    FILL preserves its inputs and does not touch glyph inputs. Abort on
    first nonzero status, so no cached setup survives a failed invocation.
    """
    lines=['(GFX_DEMO_DRAW)'];masks={};glyph_values={};rect_values={};last_shape=None
    def changed(values,fields):
        dirty=[]
        for a,v in fields:
            if values.get(a)!=v:dirty.append((a,v));values[a]=v
        _grouped_store(lines,dirty)
    def call(label,i):
        ret=f'GFX_DEMO_STREAM_RET_{i}'
        lines.extend([f'@{ret}','D=A','@14093','M=D',f'@{label}','0;JMP',f'({ret})'])
    for i,c in enumerate(commands):
        if isinstance(c,GlyphDraw):
            changed(glyph_values,[(14000,c.x),(14001,c.y),(14004,c.color)])
            # Only the active rows belong to the GFX_NATIVE_GLYPH read
            # contract; explicitly publish every active row on a new mask.
            shape=(c.w,c.h,tuple(c.rows[:c.h]))
            if not (1<=c.w<=16 and 1<=c.h<=16 and len(shape[2])==c.h):
                raise ValueError('invalid static glyph dimensions')
            if shape==last_shape:
                call('GFX_DEMO_STREAM_GLYPH',i)
            else:
                if shape not in masks:masks[shape]=len(masks)
                call(f'GFX_DEMO_STREAM_SHAPE_{masks[shape]}',i)
                last_shape=shape
            rect_values.clear()
        elif isinstance(c,Rect):
            changed(rect_values,[(13700+j,v) for j,v in enumerate((c.x,c.y,c.w,c.h,c.color))])
            call('GFX_DEMO_STREAM_RECT',i)
        else:raise ValueError('unknown static draw command')
    lines.extend(['D=0','(GFX_DEMO_DRAW_RESULT)','@14050','M=D','@14048','A=M','0;JMP'])
    for (w,h,rows),i in masks.items():
        lines.append(f'(GFX_DEMO_STREAM_SHAPE_{i})')
        _grouped_store(lines,[(14002,w),(14003,h)]+[(14032+j,v) for j,v in enumerate(rows)])
        lines.extend(['@GFX_DEMO_STREAM_GLYPH','0;JMP'])
    # Shared wrapper sets the actual native driver's trusted return and
    # checks status before jumping to the next compile-time continuation.
    for stem,ret,status,driver in (
        ('GLYPH',14005,14006,'GFX_NATIVE_GLYPH'),
        ('RECT',13720,13723,'GFX_NATIVE_FILL')):
        done=f'GFX_DEMO_STREAM_{stem}_DONE'
        lines.extend([f'(GFX_DEMO_STREAM_{stem})',f'@{done}','D=A',f'@{ret}','M=D',f'@{driver}','0;JMP',
            f'({done})',f'@{status}','D=M','@GFX_DEMO_DRAW_RESULT','D;JNE','@14093','A=M','0;JMP'])
    return '\n'.join(lines)+'\n'

def table_draw_asm(commands):
    """ROM-owned compact static scene, reload in exclusive foreground.

    Zero header denotes a rectangle, otherwise a trusted mask table pointer.
    RAM4096..6143 is file/ATX staging, reused only during DESKTOP draw when
    no file/app transaction is active. Each invocation rebuilds all used
    words; no persistent table or app-owned values are trusted.
    """
    base=4096
    end=base+sum(4 if isinstance(c,GlyphDraw) else 6 for c in commands)
    stream=[];masks={};data=[]
    for c in commands:
        if isinstance(c,Rect):
            stream.extend((0,c.x,c.y,c.w,c.h,c.color))
        elif isinstance(c,GlyphDraw):
            shape=(c.w,c.h,tuple(c.rows[:c.h]))
            if not (1<=c.w<=16 and 1<=c.h<=16 and len(shape[2])==c.h):
                raise ValueError("invalid static glyph dimensions")
            if shape not in masks:
                masks[shape]=end+len(data)
                data.extend((c.w,c.h,*shape[2]))
            stream.extend((masks[shape],c.x,c.y,c.color))
        else:raise ValueError("unknown static draw command")
    limit=end+len(data)
    if base+len(stream)!=end or limit>6144:raise ValueError("static desktop table exceeds staging")
    lines=["// Exclusive ROM-owned static scene, RAM4096..6143.", "(GFX_DEMO_DRAW)"]
    # The entire exclusive table is rebuilt each time. Clear only its
    # exact used span, then emit nonzero literals. This saves two ROM
    # words for every zero-valued field, without assuming RAM reset.
    if limit>base:lines.extend([f"@{base}","D=A","@14097","M=D","(GFX_TABLE_CLEAR)",
                  "@14097","A=M","M=0","@14097","MD=M+1",
                  f"@{limit}","D=D-A","@GFX_TABLE_CLEAR","D;JLT",
                  "(GFX_TABLE_CLEAR_DONE)"])
    _grouped_store(lines,[(a,v) for a,v in enumerate(stream+data,base) if v&65535])
    lines.extend(["@4096","D=A","@14097","M=D","(GFX_TABLE_NEXT)",
                  "@14097","D=M",f"@{end}","D=D-A","@GFX_TABLE_OK","D;JEQ","@GFX_TABLE_BAD","D;JGT",
                  "@14097","A=M","D=M","@14098","M=D","@14097","M=M+1",
                  "@14098","D=M","@GFX_TABLE_RECT","D;JEQ",
                  # Glyph record has x,y,color after header; verify enough words.
                  "@14097","D=M","@3","D=D+A",f"@{end}","D=D-A","@GFX_TABLE_BAD","D;JGT",
                  # Mask pointer must allow width and height in trusted mask table.
                  "@14098","D=M",f"@{end}","D=D-A","@GFX_TABLE_BAD","D;JLT",
                  "@14098","D=M",f"@{max(0,limit-2)}","D=D-A","@GFX_TABLE_BAD","D;JGT"])
    for dest in (14000,14001,14004):
        lines.extend(["@14097","A=M","D=M",f"@{dest}","M=D","@14097","M=M+1"])
    lines.extend(["@14098","A=M","D=M","@14002","M=D",
                  "@14098","M=M+1","A=M","D=M","@14003","M=D","@14099","M=D",
                  "@GFX_TABLE_BAD","D;JLE","@16","D=D-A","@GFX_TABLE_BAD","D;JGT",
                  "@14098","M=M+1","D=M","@14099","D=D+M",f"@{limit}","D=D-A","@GFX_TABLE_BAD","D;JGT",
                  "@14032","D=A","@14100","M=D","(GFX_TABLE_ROWS)",
                  "@14098","A=M","D=M","@14100","A=M","M=D",
                  "@14098","M=M+1","@14100","M=M+1","@14099","MD=M-1","@GFX_TABLE_ROWS","D;JGT",
                  "@GFX_TABLE_GLYPH_DONE","D=A","@14005","M=D","@GFX_NATIVE_GLYPH","0;JMP",
                  "(GFX_TABLE_GLYPH_DONE)","@14006","D=M","@GFX_DEMO_DRAW_RESULT","D;JNE","@GFX_TABLE_NEXT","0;JMP",
                  "(GFX_TABLE_RECT)","@14097","D=M","@5","D=D+A",f"@{end}","D=D-A","@GFX_TABLE_BAD","D;JGT"])
    for dest in range(13700,13705):
        lines.extend(["@14097","A=M","D=M",f"@{dest}","M=D","@14097","M=M+1"])
    lines.extend(["@GFX_TABLE_RECT_DONE","D=A","@13720","M=D","@GFX_NATIVE_FILL","0;JMP",
                  "(GFX_TABLE_RECT_DONE)","@13723","D=M","@GFX_DEMO_DRAW_RESULT","D;JNE","@GFX_TABLE_NEXT","0;JMP",
                  "(GFX_TABLE_BAD)","D=1","@GFX_DEMO_DRAW_RESULT","0;JMP",
                  "(GFX_TABLE_OK)","D=0","(GFX_DEMO_DRAW_RESULT)","@14050","M=D","@14048","A=M","0;JMP"])
    return "\n".join(lines)+"\n"

def run_table_draw_asm(commands):
    """Exclusive ROM scene with shared metrics and sequential text runs.

    Rect records are unchanged (header zero). A text run carries header
    one, pen x, baseline y, color, count and fixed glyph-record pointers.
    Each immutable glyph record has width,height,left,top,advance,rows.
    A blank glyph advances the pen without making a native draw call.
    """
    base=4096
    end=base+sum(6 if isinstance(c,Rect) else 5+len(c.glyphs) for c in commands)
    stream=[];data=[];masks={}
    for c in commands:
        if isinstance(c,Rect):stream.extend((0,c.x,c.y,c.w,c.h,c.color));continue
        if not isinstance(c,TextRun) or not 1<=len(c.glyphs)<=64:raise ValueError("invalid static text run")
        stream.extend((1,c.x,c.y,c.color,len(c.glyphs)))
        for g in c.glyphs:
            w,h,left,top,advance,*rows=g
            if not (0<=w<=16 and 0<=h<=16 and bool(w)==bool(h) and -16<=left<=16 and -16<=top<=16 and 1<=advance<=32 and len(rows)==h):
                raise ValueError("invalid static glyph record")
            if any(row<0 or row>=1<<w for row in rows):raise ValueError("invalid static glyph mask")
            if g not in masks:masks[g]=end+len(data);data.extend(g)
            stream.append(masks[g])
    limit=end+len(data)
    if base+len(stream)!=end or limit>6144:raise ValueError("static run scene exceeds staging")
    lines=["// Exclusive trusted text-run scene RAM4096..6143; scratch14097..14103.","(GFX_DEMO_DRAW)"]
    if limit>base:
        lines.extend([f"@{base}","D=A","@14097","M=D","(GFX_RUN_CLEAR)",
                      "@14097","A=M","M=0","@14097","MD=M+1",f"@{limit}","D=D-A","@GFX_RUN_CLEAR","D;JLT"])
    _grouped_store(lines,[(a,v) for a,v in enumerate(stream+data,base) if v&65535])
    lines.extend(["@4096","D=A","@14097","M=D","(GFX_RUN_NEXT)",
                  "@14097","D=M",f"@{end}","D=D-A","@GFX_RUN_OK","D;JEQ","@GFX_RUN_BAD","D;JGT",
                  "@14097","A=M","D=M","@14097","M=M+1","@GFX_RUN_RECT","D;JEQ",
                  "@1","D=D-A","@GFX_RUN_BAD","D;JNE",
                  "@14097","D=M","@4","D=D+A",f"@{end}","D=D-A","@GFX_RUN_BAD","D;JGT"])
    for dest in (14101,14102,14004,14103):
        lines.extend(["@14097","A=M","D=M",f"@{dest}","M=D","@14097","M=M+1"])
    lines.extend(["@14103","D=M","@GFX_RUN_BAD","D;JLE","@64","D=D-A","@GFX_RUN_BAD","D;JGT",
                  "@14103","D=M","@14097","D=D+M",f"@{end}","D=D-A","@GFX_RUN_BAD","D;JGT",
                  "(GFX_RUN_GLYPH)","@14097","A=M","D=M","@14098","M=D","@14097","M=M+1",
                  "@14098","D=M",f"@{end}","D=D-A","@GFX_RUN_BAD","D;JLT",
                  "@14098","D=M",f"@{max(0,limit-5)}","D=D-A","@GFX_RUN_BAD","D;JGT",
                  "@14098","A=M","D=M","@14002","M=D","@GFX_RUN_BAD","D;JLT","@16","D=D-A","@GFX_RUN_BAD","D;JGT",
                  "@14098","M=M+1","A=M","D=M","@14003","M=D","@14099","M=D","@GFX_RUN_BAD","D;JLT","@16","D=D-A","@GFX_RUN_BAD","D;JGT",
                  "@14098","M=M+1","A=M","D=M","@14101","D=D+M","@14000","M=D",
                  "@14098","M=M+1","A=M","D=M","@14102","D=D+M","@14001","M=D",
                  "@14098","M=M+1","A=M","D=M","@GFX_RUN_BAD","D;JLE","@32","D=D-A","@GFX_RUN_BAD","D;JGT",
                  "@14098","A=M","D=M","@14101","M=D+M","@14098","M=M+1",
                  "@14002","D=M","@GFX_RUN_NONBLANK","D;JNE","@14003","D=M","@GFX_RUN_BAD","D;JNE","@GFX_RUN_ADVANCE","0;JMP",
                  "(GFX_RUN_NONBLANK)","@14003","D=M","@GFX_RUN_BAD","D;JEQ",
                  "@14098","D=M","@14099","D=D+M",f"@{limit}","D=D-A","@GFX_RUN_BAD","D;JGT",
                  "@14032","D=A","@14100","M=D","(GFX_RUN_ROWS)",
                  "@14098","A=M","D=M","@14100","A=M","M=D",
                  "@14098","M=M+1","@14100","M=M+1","@14099","MD=M-1","@GFX_RUN_ROWS","D;JGT",
                  "@GFX_RUN_DRAW_DONE","D=A","@14005","M=D","@GFX_NATIVE_GLYPH","0;JMP",
                  "(GFX_RUN_DRAW_DONE)","@14006","D=M","@GFX_DEMO_DRAW_RESULT","D;JNE",
                  "(GFX_RUN_ADVANCE)","@14103","MD=M-1","@GFX_RUN_GLYPH","D;JGT","@GFX_RUN_NEXT","0;JMP",
                  "(GFX_RUN_RECT)","@14097","D=M","@5","D=D+A",f"@{end}","D=D-A","@GFX_RUN_BAD","D;JGT"])
    for dest in range(13700,13705):
        lines.extend(["@14097","A=M","D=M",f"@{dest}","M=D","@14097","M=M+1"])
    lines.extend(["@GFX_RUN_RECT_DONE","D=A","@13720","M=D","@GFX_NATIVE_FILL","0;JMP",
                  "(GFX_RUN_RECT_DONE)","@13723","D=M","@GFX_DEMO_DRAW_RESULT","D;JNE","@GFX_RUN_NEXT","0;JMP",
                  "(GFX_RUN_BAD)","D=1","@GFX_DEMO_DRAW_RESULT","0;JMP","(GFX_RUN_OK)","D=0",
                  "(GFX_DEMO_DRAW_RESULT)","@14050","M=D","@14048","A=M","0;JMP"])
    return "\n".join(lines)+"\n"

def draw_asm(commands,*,compact=False,streamline=False,table=False):
    if table:return run_table_draw_asm(commands) if any(isinstance(c,TextRun) for c in commands) else table_draw_asm(commands)
    if streamline:return streamline_draw_asm(commands)
    lines=['(GFX_DEMO_DRAW)'];masks={}
    for i,c in enumerate(commands):
        glyph=isinstance(c,GlyphDraw);base=14000 if glyph else 13700
        if compact and glyph:
            # Every setup writes all shape inputs, independent of previous
            # scratch. Repeated masks share ROM, no arbitrary data pointer.
            for j,v in ((0,c.x),(1,c.y),(4,c.color)):store(lines,base+j,v)
            shape=(c.w,c.h,c.rows)
            if shape not in masks:masks[shape]=len(masks)
            label=f'GFX_DEMO_SHAPE_READY_{i}'
            lines.extend([f'@{label}','D=A','@14093','M=D',f'@GFX_DEMO_SHAPE_{masks[shape]}','0;JMP',f'({label})'])
        else:
            for j,v in enumerate((c.x,c.y,c.w,c.h,c.color)):store(lines,base+j,v)
            if glyph:
                for j,v in enumerate(c.rows):store(lines,14032+j,v)
        ret=14005 if glyph else 13720;status=14006 if glyph else 13723;label=f'GFX_DEMO_DRAW_{i}'
        lines.extend([f'@{label}','D=A',f'@{ret}','M=D',
                      '@GFX_NATIVE_GLYPH' if glyph else '@GFX_NATIVE_FILL','0;JMP',f'({label})',f'@{status}','D=M','@GFX_DEMO_DRAW_RESULT','D;JNE'])
    lines.extend(['D=0','(GFX_DEMO_DRAW_RESULT)','@14050','M=D','@14048','A=M','0;JMP'])
    for (w,h,rows),i in masks.items():
        lines.append(f'(GFX_DEMO_SHAPE_{i})')
        store(lines,14002,w);store(lines,14003,h)
        for j,v in enumerate(rows):store(lines,14032+j,v)
        lines.extend(['@14093','A=M','0;JMP'])
    return '\n'.join(lines)+'\n'

BOOT="""// Experimental native desktop display ROM, not an interactive OS.
@14049
M=0
@GFX_DEMO_INIT_DONE
D=A
@13745
M=D
@GFX_NATIVE_INIT
0;JMP
(GFX_DEMO_INIT_DONE)
@13746
D=M
@GFX_DEMO_FAILED
D;JNE
@13721
M=0
@GFX_DEMO_DRAW_DONE
D=A
@14048
M=D
@GFX_DEMO_DRAW
0;JMP
(GFX_DEMO_DRAW_DONE)
@14050
D=M
@GFX_DEMO_FAILED
D;JNE
@13744
M=1
@GFX_DEMO_PRESENT_DONE
D=A
@13745
M=D
@GFX_NATIVE_PRESENT
0;JMP
(GFX_DEMO_PRESENT_DONE)
@13746
D=M
@GFX_DEMO_FAILED
D;JNE
@14049
M=1
@GFX_DEMO_STOP
0;JMP
(GFX_DEMO_FAILED)
@14050
M=D
@13744
M=0
@14049
M=-1
(GFX_DEMO_STOP)
@GFX_DEMO_STOP
0;JMP
"""
def build(font_path,out,*,streamline=False):
    font=import_font(font_path,size=14);commands=scene(font);logical=render(commands)
    source=BOOT+draw_asm(commands,streamline=streamline)+'\n'+'\n'.join((ROOT/'Software/os'/n).read_text() for n in
        ('graphics_native_init.asm','graphics_native_present.asm','graphics_native_glyph.asm','graphics_native_clip.asm','graphics_native_fill.asm'))
    lines=source.splitlines();symbols=first_pass(lines);before=dict(symbols);bits=second_pass(lines,symbols)
    if symbols!=before or len(bits)>32768:raise ValueError('unsafe or oversized desktop ROM')
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    (out/'desktop.asm').write_text(source)
    (out/'desktop.hack').write_text('\n'.join(bits)+'\n')
    (out/'desktop.hex').write_text(''.join(f'{int(w,2):04x}\n' for w in bits))
    (out/'expected.hex').write_text(''.join(f'{(logical[i]<<8)|logical[i+1]:04x}\n' for i in range(0,len(logical),2)))
    raster720(logical).save(out/'Atlas16-Desktop-Reference-720p.png')
    meta={'rom_words':len(bits),'rectangles':sum(isinstance(c,Rect) for c in commands),'glyphs':sum(isinstance(c,GlyphDraw) for c in commands),
          'font':font.family+' '+font.style,'font_sha256':font.source_sha256,'logical_sha256':hashlib.sha256(logical).hexdigest(),
          'reference_only':True,'interactive':False}
    (out/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    return meta
def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('output',type=Path);cli.add_argument('--font',type=Path,default=ROOT/'Software/fonts/liberation-mono-2.1.5-bold.ttf')
    a=cli.parse_args();print(json.dumps(build(a.font,a.output),indent=2))
if __name__=='__main__':main()
