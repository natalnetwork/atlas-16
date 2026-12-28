#!/usr/bin/env python3
"""Atlas Native Bold 12x21: convert the selected OFL original to 1-bit rows.

This is the exact user-approved preview raster: FreeType 18 px, baseline
anchor ls at (1,16), threshold 128, never resampled. Derivative bitmap
uses the Atlas name; the original font is redistributed unmodified.
"""
from pathlib import Path
import argparse,hashlib
from PIL import Image,ImageDraw,ImageFont,features,__version__

FONT_SHA='ddce09ee3483b2d5faf61f0baba8592e76e0ac6dd4ab36683e5334c288bf5eef'
def rows(source):
    source=Path(source)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=FONT_SHA:
        raise ValueError('unexpected Liberation Mono Bold source version/hash')
    font=ImageFont.truetype(str(source),18)
    printable=set(range(32,127))|set(range(160,256))
    glyphs={}
    for c in printable:
        x0,y0,x1,y1=font.getbbox(chr(c),anchor='ls')
        if not (x0+1>=0 and x1+1<=12 and y0+16>=0 and y1+16<=21):
            raise ValueError(f'font bbox exceeds native cell: {c}')
        image=Image.new('L',(12,21))
        ImageDraw.Draw(image).text((1,16),chr(c),font=font,fill=255,anchor='ls')
        glyph=[]
        for y in range(21):
            word=0
            for x in range(12):word=(word<<1)|int(image.getpixel((x,y))>=128)
            glyph.append(word)
        glyphs[c]=glyph+[0]*11
    return [word for c in range(256) for word in ([0]*32 if c==0 else glyphs.get(c,glyphs[63]))]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    output=''.join(f'{word:03x}\n' for word in rows(a.source)).encode('ascii')
    with a.output.open('xb') as f:f.write(output)
    print(f'Atlas Native Bold: Pillow {__version__}, FreeType {features.version_module("freetype2")}; SHA256 {hashlib.sha256(output).hexdigest()}')
if __name__=='__main__':main()
