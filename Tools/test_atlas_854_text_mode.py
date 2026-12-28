#!/usr/bin/env python3
"""Actual double-buffered 854 text RTL, full 720p rasters and captured output."""
from pathlib import Path
import argparse,re,subprocess,shutil,hashlib
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
EXP=ROOT/'Hardware/experimental'
FONT=ROOT/'Software/fonts/terminus-4.48-u14n.bdf'

def independent_font():
    # Independent interpretation of the unchanged, verified BDF bitmap.
    raw=FONT.read_text(); glyphs={}
    for match in re.finditer(r'^ENCODING (\d+)\nSWIDTH [^\n]+\nDWIDTH 8 0\nBBX 8 14 0 -2\nBITMAP\n((?:[0-9A-F]{2}\n){14})ENDCHAR$',raw,re.M):
        glyphs[int(match[1])]=bytes.fromhex(match[2])
    assert len(glyphs)==1354
    packed=b''.join((bytes(14) if c==0 else glyphs[c] if 32<=c<127 or 160<=c<256 else glyphs[63])+b'\0\0' for c in range(256))
    assert hashlib.sha256(packed).hexdigest()=='9205f006fcb2657dc5890ab64ecc36eab3ad6cf07cc649403388c4a1c1501c90'
    return packed

def cells():
    # This is a fixed fixture, not a live OS screenshot. Colors default
    # to the CPC-inspired theme; use a broad attribute grid for the
    # actual palette test in the second published frame.
    a=[0x1e20]*3604
    def line(row,text,col=0):
        data=text.encode('latin-1');assert col+len(data)<=106
        a[row*106+col:row*106+col+len(data)]=[0x1e00|c for c in data]
    line(0,'ATLAS16 | ATLAS OS TEXT MODE  |  106 COLUMNS x 34 ROWS  |  854x480 / HDMI 720p60')
    line(1,'-'*106)
    line(3,'ATLAS> MOUNT');line(4,'MOUNT OK');line(5,'ATLAS> DIR')
    line(6,'A.TXT',0);line(6,'API.ATX',22);line(6,'COUNT.ATX',44);line(6,'HELLO.ATX',66)
    for row in range(7,11):
        for col in range(4):line(row,f'F{(row-7)*4+col:03}',col*22)
    line(12,'ATLAS> RUN API.ATX');line(13,'HELLO ATLAS16');line(15,'RUN OK 0x002A');line(16,'ATLAS>')
    line(19,'ABCDEFGHIJKLMNOPQRSTUVWXYZ  abcdefghijklmnopqrstuvwxyz  0123456789')
    line(20,'ÄÖÜ äöü ß  áàâã  Éê  ñ  ç   descenders: gjpqy   punct.: !?:;.,+-*/()[]{}')
    line(22,'THE 106-COLUMN GRID:');line(23,''.join(str((i+1)%10) for i in range(106)))
    line(33,'ATLAS TEXT 8x14 | TERMINUS BITMAP FONT | DEMONSTRATION FIXTURE')
    # Check top left, bottom right, every code/attribute (including all
    # 16x16 color combinations) and mixed cells, deterministic.
    b=[(((i//16)%16)<<12)|((i%16)<<8)|((i*73+19)&255) for i in range(3604)]
    b[0]=0x1e41;b[-1]=0x4fc4
    return a,b

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('outdir',type=Path);a=p.parse_args();d=a.outdir.resolve();d.mkdir(parents=True,exist_ok=False)
    glyph=independent_font();(d/'independent-font.hex').write_text(''.join(f'{v:02x}\n' for v in glyph))
    shutil.copyfile(EXP/'atlas_text8x14.hex',d/'atlas_text8x14.hex')
    for name,words in zip(('cells-a.hex','cells-b.hex'),cells()):(d/name).write_text(''.join(f'{v:04x}\n' for v in words))
    tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
    cc=[str(tool/'bin/iverilog'),'-B',str(lib)] if tool.exists() else ['iverilog']
    vm=[str(tool/'bin/vvp'),'-M',str(lib)] if tool.exists() else ['vvp']
    subprocess.run([*cc,'-g2012','-s','tb_atlas_854_text_mode','-o',str(d/'text.vvp'),str(EXP/'atlas_854_scanout.sv'),str(EXP/'atlas_854_text_mode.sv'),str(EXP/'tb_atlas_854_text_mode.sv')],check=True,cwd=d)
    subprocess.run([*vm,str(d/'text.vvp')],check=True,cwd=d)
    im=Image.open(d/'actual-frame.ppm');assert im.size==(1280,720);im.load();im.save(d/'Atlas16-Textmode-RTL-720p.png')
    print('PASS actual frame captured:',hashlib.sha256((d/'Atlas16-Textmode-RTL-720p.png').read_bytes()).hexdigest())
if __name__=='__main__':main()
