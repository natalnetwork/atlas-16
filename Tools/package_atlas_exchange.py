#!/usr/bin/env python3
"""A portable exchange preview containing real tested native runtime."""
import argparse,hashlib,struct,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/tools'))
from atlas_exchange import snapshot_folder,export_image

def package(output):
    output=Path(output)
    if output.exists() or output.is_symlink():raise ValueError('refusing existing exchange package')
    tools=ROOT/'Software/tools'
    entries={n:(tools/n).read_bytes() for n in ('atlas_exchange.py','atlasfs.py','ATLAS-EXCHANGE-DE.txt')}
    entries['Atlas-16-OS-Runtime-0.3.html']=(ROOT/'Software/simulator/Atlas-16-OS-Runtime-0.3.html').read_bytes()
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);d=p/'ATLAS-EXCHANGE';d.mkdir()
        (d/'LETTER.TXT').write_bytes(b'WINDOWS AND LINUX SAY HELLO\n')
        ins=[i for c in b'PC EXCHANGE DEMO\n' for i in [(1,c),(17,0)]]+[(1,42),(0,0)]
        (d/'HELLO.ATX').write_bytes(struct.pack('<4s6H',b'ATX1',1,16,len(ins),0,4096,0)+b''.join(struct.pack('<HH',*i) for i in ins))
        for f in d.iterdir():entries['ATLAS-EXCHANGE/'+f.name]=f.read_bytes()
        img=p/'demo-exchange.img';snapshot_folder(d,img);entries[img.name]=img.read_bytes()
        export_image(img,p/'export')
        assert {f.name:f.read_bytes() for f in (p/'export').iterdir()}=={f.name:f.read_bytes() for f in d.iterdir()}
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'x') as z:
        for name,data in sorted(entries.items()):
            i=zipfile.ZipInfo('Atlas16-Dateiaustausch/'+name,(2026,12,27,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,data)
    with zipfile.ZipFile(output) as z:
        for n,b in entries.items():assert z.read('Atlas16-Dateiaustausch/'+n)==b
    return hashlib.sha256(output.read_bytes()).hexdigest(),len(entries)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);a=p.parse_args()
    digest,n=package(a.output);print(f'PASS {n} exchange kit entries, SHA256 {digest}')
