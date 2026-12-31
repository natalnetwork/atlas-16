"""Independent renderer oracle and read-only direct-launch media fixtures."""
import argparse,hashlib,json,struct
from pathlib import Path
from atlas_graphics_font import import_font
from atlas_desktop_demo import scene,render,GlyphDraw
from atlas_desktop_missing_app import commands
from build_atlas_desktop_missing_oracle import main as prior
from atlasfs import build_image,parse_image

def main(font,sdk,out):
    prior(font,sdk,out)
    f=import_font(font);base=scene(f,escape=True,launcher=True,direct_menu=True);cmds=commands(f)
    files_label=[];x=270
    for ch in 'Files':
        g=f.glyphs[ord(ch)];files_label.append(GlyphDraw(x+g.left,218+g.top,g.width,g.height,0,g.rows));x+=g.advance
    def sha(pix):return hashlib.sha256(struct.pack('<%dH'%(len(pix)//2),*((pix[i]<<8)|pix[i+1] for i in range(0,len(pix),2)))).hexdigest()
    hashes={'desktop':sha(render(base))}
    for i in range(1,6):
        for j in range(1,4):hashes[f'{i}:{j}']=sha(render(base+cmds[0]+(cmds[i] if i<5 else files_label)+cmds[4+j]))
    (out/'oracle.json').write_text(json.dumps(hashes,indent=2)+'\n')
    raw=sdk.read_bytes();files={e.name:e.data for e in parse_image(raw).entries};d=bytearray(files['EDIT.ATX']);assert d[:4]==b'ATX3';d[4:6]=struct.pack('<H',4);files['EDIT.ATX']=bytes(d)
    deep=build_image(files);assert parse_image(deep);(out/'deep-invalid-app.img').write_bytes(deep)
    print('PASS 15 independent exact desktop dialog pixel oracles; valid filesystem with invalid deep ATX3 header')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('sdk',type=Path);p.add_argument('out',type=Path);a=p.parse_args();main(a.font,a.sdk,a.out)
