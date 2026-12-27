#!/usr/bin/env python3
"""Functional AtlasOS ROM reads an AtlasFS snapshot of an ordinary PC folder."""
import shutil,struct,subprocess,tempfile,sys
from pathlib import Path
from build_atlas_os_boot import build_boot
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/tools'))
from atlas_exchange import snapshot_folder,export_image

def main():
    node=shutil.which('node')
    if not node:raise SystemExit('Install Node.js for the native guest model.')
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);src=p/'ATLAS-EXCHANGE';src.mkdir()
        (src/'letter.txt').write_bytes(b'WINDOWS AND LINUX SAY HELLO\n')
        ins=[i for c in b'PC EXCHANGE DEMO\n' for i in [(1,c),(17,0)]]+[(1,42),(0,0)]
        binary=struct.pack('<4s6H',b'ATX1',1,16,len(ins),0,4096,0)+b''.join(struct.pack('<HH',*i) for i in ins)
        (src/'hello.atx').write_bytes(binary)
        img=p/'exchange.atlasfs';snapshot_folder(src,img);build_boot(p/'rom',shell_run=True)
        subprocess.run([node,str(ROOT/'Software/simulator/test_exchange_native.cjs'),str(p/'rom/atlas_boot.hex'),str(img)],check=True)
        dst=p/'export';export_image(img,dst)
        assert (dst/'LETTER.TXT').read_bytes()==(src/'letter.txt').read_bytes()
        assert (dst/'HELLO.ATX').read_bytes()==binary
        print('PASS exported ordinary files byte-for-byte unchanged')
if __name__=='__main__':main()
