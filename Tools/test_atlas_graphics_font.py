#!/usr/bin/env python3
"""Independent pixel/metric checks of variable-width graphics-font import."""
from pathlib import Path
import argparse,json,tempfile,subprocess,sys,hashlib
from PIL import Image,ImageDraw,ImageFont
from atlas_graphics_font import import_font,pack_json,FontError
ROOT=Path(__file__).resolve().parents[1]
def verify(path,*,proportional=False):
    pack=import_font(path,size=14)
    assert pack.source_sha256==hashlib.sha256(path.read_bytes()).hexdigest() and pack.size==14
    assert set(pack.glyphs)==set(range(32,127))|set(range(160,256))
    font=ImageFont.truetype(str(path),14,layout_engine=ImageFont.Layout.BASIC)
    checked=0
    for code,g in pack.glyphs.items():
        canvas=Image.new('L',(64,64));ImageDraw.Draw(canvas).text((24,32),chr(code),font=font,anchor='ls',fill=255)
        pixels={(i%64,i//64) for i,v in enumerate(canvas.tobytes()) if v>=128}
        actual={(24+g.left+x,32+g.top+y) for y,r in enumerate(g.rows[:g.height]) for x in range(g.width) if r>>x&1}
        assert actual==pixels,(code,actual^pixels)
        assert 1<=g.width<=16 and 1<=g.height<=16 and 1<=g.advance<=32
        assert len(g.rows)==16 and not any(g.rows[g.height:]) and all(r>>g.width==0 for r in g.rows)
        assert g.advance==int(font.getlength(chr(code))+.5)
        checked+=len(pixels)
    assert pack.glyphs[32].rows==(0,)*16
    assert pack.glyphs[ord('g')].top+pack.glyphs[ord('g')].height>0
    if proportional:assert pack.glyphs[ord('W')].advance>pack.glyphs[ord('i')].advance
    blob=pack_json(pack)
    assert blob==pack_json(import_font(path,size=14))
    obj=json.loads(blob);assert len(obj['glyphs'])==191 and obj['source_sha256']==pack.source_sha256
    print(f'PASS {pack.family} {pack.style}: 191 glyph masks, {checked} independent foreground pixels, W/i advances {pack.glyphs[87].advance}/{pack.glyphs[105].advance}, JSON {len(blob)} bytes')
    return pack
def main():
    cli=argparse.ArgumentParser();cli.add_argument('--freesans',type=Path);a=cli.parse_args()
    owned=ROOT/'Software/fonts/liberation-mono-2.1.5-bold.ttf'
    verify(owned)
    if a.freesans:verify(a.freesans,proportional=True)
    for kwargs in ({'size':0},{'size':40},{'codepoints':[0x10ffff]},{'codepoints':[32,32]}):
        try:import_font(owned,**kwargs)
        except FontError:pass
        else:raise AssertionError(('invalid font import accepted',kwargs))
    with tempfile.TemporaryDirectory() as td:
        out=Path(td)/'font.json'
        cmd=[sys.executable,str(ROOT/'Tools/atlas_graphics_font.py'),str(owned),str(out)]
        subprocess.run(cmd,check=True);digest=hashlib.sha256(out.read_bytes()).digest()
        subprocess.run(cmd+['--check'],check=True)
        assert subprocess.run(cmd,capture_output=True).returncode!=0 and hashlib.sha256(out.read_bytes()).digest()==digest
if __name__=='__main__':main()
