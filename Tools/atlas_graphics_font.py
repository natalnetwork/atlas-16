#!/usr/bin/env python3
"""Local TTF/OTF to bounded proportional native glyph-command masks.

Font data is a separate input under its own license. No font bundled or
downloaded by this utility, no text-mode font changes. LSB-left masks;
coordinates are offsets relative to the pen and baseline.
"""
from dataclasses import dataclass
from pathlib import Path
import argparse,hashlib,json,io
from PIL import Image,ImageFont,ImageDraw,__version__ as PILLOW_VERSION,features
from fontTools.ttLib import TTFont,TTLibError
class FontError(ValueError):pass
PRINTABLE=tuple(range(32,127))+tuple(range(160,256))
@dataclass(frozen=True)
class Glyph:
    width:int
    height:int
    left:int
    top:int
    advance:int
    rows:tuple[int,...]
@dataclass(frozen=True)
class FontPack:
    family:str
    style:str
    size:int
    ascent:int
    descent:int
    source_sha256:str
    glyphs:dict[int,Glyph]

def import_font(path,*,size=14,codepoints=None):
    path=Path(path)
    if type(size) is not int or not 1<=size<=16:raise FontError('logical font size 1..16 px')
    codes=PRINTABLE if codepoints is None else tuple(codepoints)
    if not codes or len(codes)>256 or any(type(c) is not int or not 0<=c<=0x10ffff for c in codes) or len(codes)!=len(set(codes)):
        raise FontError('unique bounded glyph codepoints required')
    try:
        with path.open('rb') as f:data=f.read(16*1024*1024+1)
        if len(data)>16*1024*1024:raise FontError('font file too large')
        with TTFont(io.BytesIO(data),lazy=True) as tt:
            cmap=tt.getBestCmap() or {}
            if any(c not in cmap for c in codes):raise FontError('glyph not in input cmap')
        font=ImageFont.truetype(io.BytesIO(data),size,layout_engine=ImageFont.Layout.BASIC)
    except (OSError,TTLibError,ValueError) as e:
        if isinstance(e,FontError):raise
        raise FontError('invalid or unreadable local font') from e
    result={}
    for code in sorted(codes):
        ch=chr(code);left,top,right,bottom=font.getbbox(ch,anchor='ls')
        width,height=right-left,bottom-top
        advance=int(font.getlength(ch)+.5)
        if not (0<=width<=16 and 0<=height<=16 and -16<=left<=16 and -16<=top<=16 and 1<=advance<=32):
            raise FontError(f'U+{code:04X} exceeds native glyph bounds at size {size}')
        if width==0 or height==0:
            result[code]=Glyph(1,1,0,0,advance,(0,)*16);continue
        bitmap=Image.new('L',(width,height))
        ImageDraw.Draw(bitmap).text((-left,-top),ch,font=font,anchor='ls',fill=255)
        bits=bitmap.tobytes()
        rows=tuple(sum((1<<x) for x in range(width) if bits[y*width+x]>=128) for y in range(height))
        result[code]=Glyph(width,height,left,top,advance,rows+(0,)*(16-height))
    family,style=font.getname();ascent,descent=font.getmetrics()
    return FontPack(family,style,size,ascent,descent,hashlib.sha256(data).hexdigest(),result)

def pack_json(pack):
    obj={'format':'atlas-graphics-mask-1','family':pack.family,'style':pack.style,'size_px':pack.size,
         'ascent':pack.ascent,'descent':pack.descent,'source_sha256':pack.source_sha256,
         'rasterizer':{'pillow':PILLOW_VERSION,'freetype':features.version_module('freetype2'),'layout':'BASIC','threshold':128},
         'glyphs':{str(code):{'width':g.width,'height':g.height,'left':g.left,'top':g.top,'advance':g.advance,'rows':list(g.rows)}
                   for code,g in sorted(pack.glyphs.items())}}
    return (json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n').encode('utf-8')

def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('font',type=Path);cli.add_argument('output',type=Path)
    cli.add_argument('--size',type=int,default=14);cli.add_argument('--check',action='store_true');a=cli.parse_args()
    pack=import_font(a.font,size=a.size);data=pack_json(pack)
    if a.check:
        if a.output.read_bytes()!=data:raise FontError('generated font mask differs')
    else:
        with a.output.open('xb') as f:f.write(data)
    print(f'{pack.family} {pack.style}: {len(pack.glyphs)} native graphical masks, SHA256 {hashlib.sha256(data).hexdigest()}')
if __name__=='__main__':main()
