"""Strict, fixed 8x14 BDF -> Atlas Text glyph ROM (MSB-left, 256 x 16).

This is only the text-mode system-font import. Graphics fonts have a
separate future renderer and are not subject to these restrictions.
"""
from pathlib import Path
import argparse,hashlib,re
class FontError(ValueError):pass

def import_bdf(text):
    if not isinstance(text,str) or len(text)>1_000_000:raise FontError('BDF source size')
    lines=text.splitlines()
    def require(ok,message):
        if not ok:raise FontError(message)
    require(lines and lines[0]=='STARTFONT 2.1','BDF version')
    require(lines[-1]=='ENDFONT','missing or trailing ENDFONT')
    first=next((i for i,l in enumerate(lines) if l.startswith('CHARS ')),None)
    require(first is not None,'missing CHARS')
    header=lines[:first]
    require(header.count('FONTBOUNDINGBOX 8 14 0 -2')==1,'fixed 8x14 bounding box required')
    require(sum(l.startswith('FONTBOUNDINGBOX ') for l in header)==1,'ambiguous bounding box')
    require(sum(l in ('SPACING "C"','SPACING "M"') for l in header)==1 and
            sum(l.startswith('SPACING ') for l in header)==1,'fixed-pitch font required')
    require(header.count('FONT_ASCENT 12')==1 and header.count('FONT_DESCENT 2')==1,'font baseline geometry')
    m=re.fullmatch(r'CHARS ([0-9]{1,5})',lines[first]);require(m is not None,'invalid glyph count')
    count=int(m[1]);require(1<=count<=4096,'glyph count limit')
    idx=first+1;glyphs={}
    for _ in range(count):
        require(idx+20<len(lines) and lines[idx].startswith('STARTCHAR '),'missing glyph')
        code=re.fullmatch(r'ENCODING ([0-9]{1,7})',lines[idx+1])
        require(code is not None,'unsupported glyph encoding')
        value=int(code[1]);require(0<=value<=0x10ffff and value not in glyphs,'invalid or duplicate code')
        require(re.fullmatch(r'SWIDTH [0-9]+ 0',lines[idx+2]) is not None,'invalid scalable width')
        require(lines[idx+3]=='DWIDTH 8 0','proportional or incompatible advance')
        require(lines[idx+4]=='BBX 8 14 0 -2','inconsistent glyph matrix')
        require(lines[idx+5]=='BITMAP','missing bitmap')
        rows=lines[idx+6:idx+20]
        require(len(rows)==14 and all(re.fullmatch(r'[0-9a-fA-F]{2}',r) for r in rows),'invalid bitmap row')
        require(lines[idx+20]=='ENDCHAR','invalid glyph end')
        glyphs[value]=bytes.fromhex(''.join(rows));idx+=21
    require(idx==len(lines)-1,'glyph count mismatch or trailing data')
    return glyphs

def pack_font(glyphs):
    required=set(range(32,127))|set(range(160,256))
    if not required<=glyphs.keys():raise FontError('printable ASCII/Latin-1 coverage required')
    if any(not isinstance(glyphs[c],bytes) or len(glyphs[c])!=14 for c in required):
        raise FontError('invalid fixed glyph')
    result=bytearray()
    for c in range(256):
        bitmap=bytes(14) if c==0 else glyphs[c] if c in required else glyphs[63]
        result+=bitmap+b'\0\0'
    return bytes(result)

def hex_font(data):return ''.join(f'{v:02x}\n' for v in data)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('bdf',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--check',action='store_true');a=p.parse_args()
    glyphs=import_bdf(a.bdf.read_text());packed=pack_font(glyphs);rendered=hex_font(packed)
    if a.check:
        if a.output.read_text()!=rendered:raise FontError('generated glyph ROM mismatch')
    else:
        with a.output.open('x') as out:out.write(rendered)
    print(f'PASS {len(glyphs)} fixed cells, 191 printable Latin-1 glyphs, ROM SHA256 {hashlib.sha256(packed).hexdigest()}')
if __name__=='__main__':main()
