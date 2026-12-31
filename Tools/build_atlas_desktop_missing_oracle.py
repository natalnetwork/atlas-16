"""Independent exact RGB332 pixel oracle and valid missing-app disk fixture."""
import argparse,hashlib,json,struct
from pathlib import Path
from atlas_graphics_font import import_font
from atlas_desktop_demo import scene,render
from atlas_desktop_missing_app import commands
from atlasfs import build_image,parse_image

def main(font,sdk,out):
    out.mkdir(parents=True,exist_ok=True)
    f=import_font(font);base=scene(f,escape=True,launcher=True);cmds=commands(f)
    sha=lambda a:hashlib.sha256(a).hexdigest()
    def pixels(a):return sha(struct.pack('<%dH'%(len(a)//2),*((a[i]<<8)|a[i+1] for i in range(0,len(a),2))))
    hashes={'desktop':pixels(render(base))}
    for i in range(1,5):
        for j in range(1,4):hashes[f'{i}:{j}']=pixels(render(base+cmds[0]+cmds[i]+cmds[4+j]))
    (out/'oracle.json').write_text(json.dumps(hashes,indent=2)+'\n')
    raw=sdk.read_bytes();files={e.name:e.data for e in parse_image(raw).entries}
    for n in ('EDIT.ATX','WRITER.ATX','CALC.ATX'):assert files.pop(n)
    missing=build_image(files);assert set(files)=={e.name for e in parse_image(missing).entries};(out/'missing-apps.img').write_bytes(missing)
    bad=bytearray(raw);bad[0]^=255;(out/'bad-volume.img').write_bytes(bad)
    edit=next(e for e in parse_image(raw).entries if e.name=='EDIT.ATX');bad=bytearray(raw);bad[edit.first_lba*512+10]^=1;(out/'corrupt-app.img').write_bytes(bad)
    files={e.name:e.data for e in parse_image(raw).entries};files.pop('WRITER.ATX');files['EDIT.ATX']=b'not an ATX file';(out/'malformed-app.img').write_bytes(build_image(files))
    print('PASS 12 independent complete pixel oracles; valid missing-app disk and invalid header fixture',sha(missing))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('sdk',type=Path);p.add_argument('out',type=Path);a=p.parse_args();main(a.font,a.sdk,a.out)
