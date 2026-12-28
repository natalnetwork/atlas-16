"""Verify every native 1-bit glyph against the user's selected pixel preview."""
from pathlib import Path
import tempfile, hashlib, subprocess, sys
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
FONT=ROOT/'Software/fonts/liberation-mono-2.1.5-bold.ttf'
ROM=ROOT/'Hardware/experimental/atlas_native12x21.hex'
font=ImageFont.truetype(str(FONT),18)
checks=0
def ref(code):
    img=Image.new('L',(12,21))
    if code:
        ImageDraw.Draw(img).text((1,16),chr(code),font=font,fill=255,anchor='ls')
    return img
# Test independently from generator; check exact preview threshold, all rows.
def main():
    global checks
    assert hashlib.sha256(FONT.read_bytes()).hexdigest()=='ddce09ee3483b2d5faf61f0baba8592e76e0ac6dd4ab36683e5334c288bf5eef'
    words=[int(line,16) for line in ROM.read_text().splitlines()]
    assert len(words)==256*32
    for code in range(256):
        c=code if code==0 or 32<=code<=126 or 160<=code<=255 else 63
        img=ref(c)
        for y in range(32):
            for x in range(12):
                expected=y<21 and img.getpixel((x,y))>=128
                assert ((words[code*32+y]>>(11-x))&1)==expected,(code,y,x)
                checks+=1
    with tempfile.TemporaryDirectory() as td:
        new=Path(td)/'native.hex'
        subprocess.run([sys.executable,str(ROOT/'Tools/build_atlas_native_font.py'),str(FONT),str(new)],check=True)
        assert new.read_bytes()==ROM.read_bytes()
    print(f'PASS {checks} exact 1-bit glyph comparisons, 8192 ROM rows, byte-identical rebuild')
if __name__=='__main__':main()
