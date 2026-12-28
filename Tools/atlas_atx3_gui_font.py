"""Generate bounded AFN1 graphical font resource from a licensed local font.

The resource is data, not guest code. All glyph drawing and widgets stay
in trusted ROM. A complete validated resource fits AtlasFS's 4096-byte
file cap; no external font file is downloaded or embedded automatically.
"""
from pathlib import Path
import argparse,struct,hashlib
from atlas_graphics_font import Glyph,import_font
BANKS=(213,214)
FIRST=32;COUNT=95;RECORD=21;HEADER=8;WORDS=HEADER+COUNT*RECORD
MAGIC=(0x4641,0x314e) # bytes AFN1
def encode_font(pack):
    if set(pack.glyphs)!=set(range(FIRST,FIRST+COUNT)):raise ValueError("AFN1 requires ASCII 32..126")
    words=[*MAGIC,1,FIRST,COUNT,RECORD,pack.ascent,pack.ascent+pack.descent]
    for code in range(FIRST,FIRST+COUNT):
        g=pack.glyphs[code]
        words.extend((g.width,g.height,g.left&65535,g.top&65535,g.advance,*g.rows))
    raw=struct.pack(f"<{WORDS}H",*words);decode_font(raw)
    return raw
def decode_font(raw):
    if len(raw)!=WORDS*2:raise ValueError("AFN1 length")
    w=struct.unpack(f"<{WORDS}H",raw)
    if w[:6]!=(*MAGIC,1,FIRST,COUNT,RECORD) or not 1<=w[6]<=16 or not w[6]<=w[7]<=32:raise ValueError("AFN1 header")
    def signed(a):return a-65536 if a>=32768 else a
    glyphs={}
    for i in range(COUNT):
        width,height,left,top,advance,*rows=w[HEADER+i*RECORD:HEADER+(i+1)*RECORD]
        left,top=signed(left),signed(top)
        if not (1<=width<=16 and 1<=height<=16 and -16<=left<=16 and -16<=top<=16 and 1<=advance<=32):raise ValueError("AFN1 metrics")
        if any(v>>width for v in rows[:height]) or any(rows[height:]):raise ValueError("AFN1 rows")
        glyphs[FIRST+i]=Glyph(width,height,left,top,advance,tuple(rows))
    return glyphs
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("font",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--check",action="store_true");a=p.parse_args()
    f=import_font(a.font,size=14,codepoints=range(FIRST,FIRST+COUNT));data=encode_font(f)
    if a.check:
        if a.output.read_bytes()!=data:raise ValueError("AFN1 differs")
    else:
        with a.output.open("xb") as out:out.write(data)
    print(f"AFN1 {f.family} {f.style}, {len(data)} bytes, SHA256 {hashlib.sha256(data).hexdigest()}, source SHA256 {f.source_sha256}")
if __name__=="__main__":main()
